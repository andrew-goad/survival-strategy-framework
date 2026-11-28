"""Reconcile Pittsburgh's last-challenge case from the dated MLB feed and middle-plane Statcast records."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_tracking import compare, edge_inches, tracking_rows
from qualify import replay
from value import alternatives

GAME = 824695
PITCH = 'b21e7051-d486-3b66-bd09-9d40c72302f9'
STORY = 'https://www.mlb.com/pirates/news/nick-gonzales-tries-to-take-back-abs-challenge-but-wins-anyway'
FEED = f'https://statsapi.mlb.com/api/v1.1/game/{GAME}/feed/live'
MIRROR = 'https://github.com/sportsdataverse/sportsdataverse-data/releases/download/mlb_statcast/mlb_statcast_2026.csv.gz'
SOURCES = [
    dict(name='MLB reporting on the signal and measured location', url=STORY),
    dict(name='Official Gameday play-by-play', url=f'https://www.mlb.com/gameday/{GAME}/final/play-by-play'),
    dict(name='Official Gameday JSON', url=FEED),
    dict(name='Statcast Search field definitions', url='https://baseballsavant.mlb.com/csv-docs'),
    dict(name='2026 Statcast archive used for this replay', url=MIRROR),
    dict(name='Tom Tango’s historical run-expectancy table', url='https://tangotiger.com/images/uploads/re288_recursive.png')
]


def hashfile(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def acquire_rows(feed, tracking):
    game = json.loads(feed.read_bytes())
    meta, live = game['gameData'], game['liveData']
    umpire = next(o['official']['fullName'] for o in live['boxscore']['officials'] if o['officialType']=='Home Plate')
    if (game['gamePk'],meta['datetime']['officialDate'],meta['venue']['name'],umpire) != (GAME,'2026-04-10','Wrigley Field','Roberto Ortiz'):
        raise ValueError('Feed identity, venue, or plate umpire differs from the featured case.')
    source = list(tracking_rows(tracking, {str(GAME)}))
    pitches, clubs = replay(game)
    checked = compare([{k:str(v) for k,v in row.items()} for row in pitches], source)
    if checked['joined'] != 298 or len(source) != 298 or checked['reviewed_disagreements']:
        raise ValueError('Pitch joins or adjudicated calls differ from the featured game.')
    indexed = {(int(row['at_bat_number']), int(row['pitch_number'])):row for row in source}
    players = game['gameData']['players']
    def name(identifier):
        return players['ID'+str(identifier)]['fullName']
    rows = []
    for pitch in pitches:
        lookup = (pitch['pa'],pitch['pitch'])
        s = indexed[lookup]
        play = game['liveData']['plays']['allPlays'][pitch['pa'] - 1]
        event = next(e for e in play['playEvents'] if e.get('playId') == pitch['pitch_id'])
        assert play['about']['atBatIndex'] + 1 == pitch['pa']
        rows.append(dict(pa=pitch['pa'], pitch=pitch['pitch'], id=pitch['pitch_id'],
                         inning=pitch['inning'], half=pitch['half'], outs=int(s['outs_when_up']),
                         bases=sum(1 << i for i, key in enumerate(('on_1b','on_2b','on_3b')) if s[key]),
                         balls=pitch['balls_before'], strikes=pitch['strikes_before'],
                         away_score=int(s['away_score']), home_score=int(s['home_score']),
                         batter=name(pitch['batter']), pitcher=name(pitch['pitcher']),
                         catcher=name(s['fielder_2']), type=event['details'].get('type',{}).get('description',''),
                         mph=event['pitchData'].get('startSpeed',''),
                         original_call=pitch['original_call'], final_call=pitch['final_call'], adverse_team=pitch['adverse_team'],
                         decision=pitch['decision'], away_before=pitch['away_before'], home_before=pitch['home_before'],
                         challenger=name(pitch['challenger']) if pitch['challenger'] else '',
                         pa_result=play['result']['event'], plate_x=s['plate_x'],plate_z=s['plate_z'],
                         sz_bot=s['sz_bot'],sz_top=s['sz_top']))
    payload = io.StringIO(newline='')
    writer = csv.DictWriter(payload, rows[0].keys(),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return payload.getvalue().encode('utf-8'), clubs


def case_value(row):
    ball, strike = alternatives(*(int(row[k]) for k in ('outs','bases','balls','strikes')))
    return dict(ball_expected_runs=ball/100,strike_expected_runs=strike/100,potential_gain_runs=(ball-strike)/100)


def make_case(evidence):
    rows = list(csv.DictReader(io.StringIO(evidence.decode('utf-8'),newline='')))
    markers = [i for i,r in enumerate(rows) if r['id'] == PITCH]
    if len(markers) != 1:
        raise ValueError('Featured pitch must appear exactly once in the game.')
    i = markers[0]
    mark = rows[i]
    after = rows[i+1:]
    takes = [r for r in after if r['adverse_team']=='134' and r['decision'] in ('presumed-pass','overturned','confirmed')]
    if not takes or any(r['away_before'] != '1' for r in takes):
        raise ValueError('Unexpected change to the observed inventory after the featured decision.')
    for r in takes:
        if edge_inches(r) is None:
            raise ValueError('Missing tracking on a later pitch in scope.')
    value = case_value(mark)
    higher = [r for r in takes if case_value(r)['potential_gain_runs'] > value['potential_gain_runs']]
    def inferred_change(r):
        if r['decision'] in ('confirmed','overturned'):
            return r['decision']=='overturned'
        return ('ball' if edge_inches(r)>0 else 'strike') != r['original_call']
    highest = max(takes,key=lambda r:case_value(r)['potential_gain_runs'])
    priors = [dict(pa=int(r['pa']),pitch=int(r['pitch']),inning=int(r['inning']),half=r['half'],
                   challenger=r['challenger'], batter=r['batter'],pitcher=r['pitcher'],before_count=r['balls']+'–'+r['strikes'],
                   original_call=r['original_call'],official_call=r['final_call'],ruling=r['decision'],
                   stock_before=int(r['away_before']),stock_after=int(r['away_before'])-int(r['decision']=='confirmed'))
              for r in rows[:i] if r['decision'] in ('overturned','confirmed') and r['adverse_team']=='134']
    end_score = {'PIT':int(rows[-1]['away_score']),'CHC':int(rows[-1]['home_score'])}
    if (int(mark['pa']),int(mark['pitch']),mark['decision'],mark['away_before'])!=(49,4,'overturned','1'):
        raise ValueError('Featured pitch key, ruling or inventory differs.')
    return dict(game_pk=GAME,at_bat_number=49,pitch_number=4,play_id=PITCH,
        before=dict(date='2026-04-10',park='Wrigley Field',away='Pittsburgh Pirates',home='Chicago Cubs',
                    inning=int(mark['inning']),half=mark['half'],outs=int(mark['outs']),bases='empty',base_mask=int(mark['bases']),
                    balls=int(mark['balls']),strikes=int(mark['strikes']),score={'PIT':int(mark['away_score']),'CHC':int(mark['home_score'])},
                    batter=mark['batter'],pitcher=mark['pitcher'],catcher=mark['catcher'],umpire='Roberto Ortiz',
                    original_call=mark['original_call'],pitch_type=mark['type'],team='PIT',
                    stock=int(mark['away_before']),opposing_stock=int(mark['home_before']),prior_pittsburgh_challenges=priors,
                    count_values=value),
        reveal=dict(signal='Gonzales started to signal, then tried to withdraw. Ortiz accepted the initial request.',
                    ruling=mark['decision'],official_call=mark['final_call'],post_count='1–2',pirates_remaining=1,
                    speed_mph=float(mark['mph']),mlb_reported_inches_outside=1.3,
                    tracking=dict(**{k:float(mark[k]) for k in ('plate_x','plate_z','sz_bot','sz_top')},
                                  units='feet',perspective='catcher',plane='middle of the plate',
                                  half_plate_inches=8.5,assumed_ball_radius_inches=1.45,
                                  estimated_edge_inches_outside=round(edge_inches(mark),6)),
                    later_pitches_in_pa=sum(r['pa']==mark['pa'] for r in after),
                    pa_result=mark['pa_result'],fielder='Ian Happ',final_score=end_score),
        later=dict(scope='Observed regulation sequence after the successful review',total_pitches=len(after),
                   pittsburgh_adverse_takes_with_inventory=len(takes),pittsburgh_issued_challenges=sum(r['decision']!='presumed-pass' for r in takes),
                   presumed_passes=sum(r['decision']=='presumed-pass' for r in takes),
                   higher_potential_count=len(higher),same_potential_count=sum(case_value(r)['potential_gain_runs']==value['potential_gain_runs'] for r in takes),
                   correctable_proxy_count=sum(inferred_change(r) for r in takes),
                   higher_and_correctable_proxy_count=sum(inferred_change(r) for r in higher),
                   nearest_later_margin_to_estimated_zone_boundary_inches=round(min(abs(edge_inches(r)) for r in takes),6),
                   final_pirates_remaining=1,regulation_outcome='regulation ended without a later qualifying pitch',
                   highest_potential=dict(pa=int(highest['pa']),pitch=int(highest['pitch']),id=highest['id'],inning=int(highest['inning']),
                     half=highest['half'],outs=int(highest['outs']),base_mask=int(highest['bases']),before_count=highest['balls']+'–'+highest['strikes'],
                     original_call=highest['original_call'],batter=highest['batter'],pitcher=highest['pitcher'],potential_gain_runs=case_value(highest)['potential_gain_runs'],
                     estimated_edge_inches_outside=round(edge_inches(highest),6),estimated_correctable=inferred_change(highest)),
                   interpretation='Eligibility on passed pitches and their potential corrections are inferred. A pass on the original strike three would have ended this plate appearance immediately.'),
        evidence=dict(ordered_pitches=len(rows),ledger_csv_sha256=hashlib.sha256(evidence).hexdigest()),sources=SOURCES)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--feed',type=Path,help='Official Gameday live JSON for game 824695.')
    parser.add_argument('--tracking',type=Path,help='2026 Statcast CSV or CSV.gz with this game.')
    parser.add_argument('--output',type=Path,help='New folder for rebuilding the evidence and case JSON.')
    a=parser.parse_args()
    if a.feed is None and a.tracking is None and a.output is None:
        raw=gzip.decompress((HERE/'case-evidence.csv.gz').read_bytes())
        actual=make_case(raw)
        if actual!=json.loads((HERE/'case.json').read_text(encoding='utf-8')):
            raise ValueError('Case and independent replay of bundled ledger differ.')
        print(json.dumps(actual,indent=2,ensure_ascii=False))
        return
    if not all([a.feed,a.tracking,a.output]):
        parser.error('Supply --feed, --tracking and a new --output folder together.')
    raw,summary=acquire_rows(a.feed,a.tracking)
    if (summary['away']['remaining'],summary['home']['remaining'])!=(1,2):
        raise ValueError('Official game counters differ.')
    case=make_case(raw)
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/'case.json').write_text(json.dumps(case,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    (a.output/'case-evidence.csv.gz').write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(gamepk=GAME,feed_sha256=hashfile(a.feed),tracking_file_sha256=hashfile(a.tracking),
                     game_counters=summary,ledger_sha256=case['evidence']['ledger_csv_sha256']),indent=2))


if __name__=='__main__':
    main()
