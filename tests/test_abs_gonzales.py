"""Independently reconstruct the two questions for the observed Pittsburgh case."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import unittest


STUDY = Path(__file__).resolve().parents[1]/'labs/abs_challenges/forecast_study'


class GonzalesCase(unittest.TestCase):
    def setUp(self):
        self.raw = gzip.decompress((STUDY/'case-evidence.csv.gz').read_bytes())
        self.rows = list(csv.DictReader(io.StringIO(self.raw.decode())))
        self.case = json.loads((STUDY/'case.json').read_text(encoding='utf-8'))

    def test_pitch_identity_and_prior_stock(self):
        self.assertEqual(len(self.rows), 298)
        self.assertEqual(len({r['id'] for r in self.rows}), len(self.rows))
        self.assertEqual(self.case['evidence']['ledger_csv_sha256'], hashlib.sha256(self.raw).hexdigest())
        marker = next(i for i,r in enumerate(self.rows) if r['id']==self.case['play_id'])
        r = self.rows[marker]
        self.assertEqual((r['pa'],r['pitch'],r['inning'],r['outs'],r['bases'],r['balls'],r['strikes']), ('49','4','7','1','0','0','2'))
        self.assertEqual((r['away_score'],r['home_score'],r['pitcher'],r['batter']), ('2','0','Caleb Thielbar','Nick Gonzales'))
        priors = [x for x in self.rows[:marker] if x['decision'] in ('confirmed','overturned') and x['adverse_team']=='134']
        self.assertEqual([(x['challenger'],x['decision']) for x in priors], [('Joey Bart','overturned'),('Joey Bart','confirmed')])
        self.assertEqual((r['original_call'],r['final_call'],r['decision'],r['away_before']),('strike','ball','overturned','1'))
        self.assertEqual(sum(x['pa']==r['pa'] for x in self.rows[marker+1:]),4)
        self.assertEqual(r['pa_result'],'Flyout')

    def test_observed_regulation_path_and_value(self):
        from math import hypot
        # Compute every later proxy directly from middle-plane tracking and the opposing team's original call.
        later = [r for r in self.rows if (int(r['pa']),int(r['pitch']))>(49,4)]
        self.assertEqual(len(later),87)
        own = [r for r in later if r['adverse_team']=='134']
        self.assertEqual(len(own),27)
        self.assertTrue(all(r['decision']=='presumed-pass' and r['away_before']=='1' for r in own))
        for row in own:
            x,z,low,high=(float(row[k])*12 for k in ('plate_x','plate_z','sz_bot','sz_top'))
            gap = hypot(max(abs(x)-8.5,0),max(low-z,z-high,0))-1.45
            self.assertGreater(abs(gap),1.3)
            self.assertEqual('ball' if gap>0 else 'strike',row['original_call'])
        self.assertEqual(self.case['later']['higher_and_correctable_proxy_count'],0)
        self.assertEqual(self.case['later']['higher_potential_count'],12)
        self.assertEqual(self.case['before']['count_values'],{'ball_expected_runs':.22,'strike_expected_runs':.10,'potential_gain_runs':.12})
        self.assertEqual(self.case['later']['highest_potential']['potential_gain_runs'],.44)
        # The prospective section serves a reader at the call. The featured pitch's true call is in the reveal.
        self.assertFalse({'ruling','mlb_reported_inches_outside','tracking','final_score','pa_result'} & self.case['before'].keys())

if __name__=='__main__':
    unittest.main()
