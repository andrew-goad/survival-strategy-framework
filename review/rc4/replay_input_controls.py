"""Exercise the three input/median corrections through the shipped entry points."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(args):
    return subprocess.run(args, text=True, capture_output=True, env={
        **os.environ, 'OPENBLAS_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'})


def digest_tree(folder):
    return {p.relative_to(folder).as_posix(): fingerprint(p)
            for p in sorted(folder.rglob('*')) if p.is_file()}


def study_command(options, data, definition, destination):
    return [options.pwsh, '-NoProfile', '-File', str(options.root / 'Run-Showcase.ps1'),
            '-Lab', 'YourQuestion', '-Config', str(definition), '-Data', str(data),
            '-OutputDirectory', str(destination), '-Python', options.python]


def replay_median(options, stage):
    question = dict(question='When are tickets resolved?', entry='Ticket opened', event='First resolution',
                    censor='Administrative cutoff', unit='days', horizon=12,
                    id_col='id', duration_col='time', event_col='event', predictors=[])
    config = stage / 'median.json'
    config.write_text(json.dumps(question))
    submitted = []
    results = {}
    for case, size, censored, expected in [('late events', 24, False, 12), ('censored tail', 24, True, 12),
                                            ('above half', 25, False, 300), ('above half, censored', 25, True, None)]:
        rows = [dict(id=i + 1, time=(i + 1 if i < 12 else 13 if censored else 288 + i),
                     event=int(i < 12 or not censored)) for i in range(size)]
        data = stage / (case + '.csv')
        write_csv(data, rows)
        submitted.append((case, data, expected))
        output = stage / (case + '-report')
        p = run(study_command(options, data, config, output))
        if p.returncode:
            raise RuntimeError(p.stderr)
        km = json.loads((output / 'result.json').read_text())['kaplan_meier']
        results[case] = {'expected': expected, 'native_median': km['median_event_time'], 'records': km['records'],
                         'event_free_day_12': km['event_free_at_horizon']}
    if options.chromium:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=options.chromium, args=['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage'])
            page = browser.new_page()
            page.goto((options.root / 'docs/showcase/index.html').as_uri() + '#apply')
            closed_drawer = page.locator('details#workbench:not([open]) > summary')
            if closed_drawer.count():
                closed_drawer.click()
            for case, path, expected in submitted:
                page.locator('#qs-file').set_input_files(path)
                page.wait_for_function("name => document.querySelector('#qs-source').textContent.startsWith(name + ' ·')",
                                       arg=path.name)
                for key in ['question', 'entry', 'event', 'censor', 'unit', 'horizon']:
                    page.locator('#qs-' + key).fill(str(question[key]))
                for key in ['id_col', 'duration_col', 'event_col']:
                    page.locator('#qs-' + key).select_option(question[key])
                page.locator('#qs-run').click()
                page.locator('.qs-interpretation summary').click()
                instructions = page.locator('.qs-interpretation p').all_inner_texts()
                matched = next((t for t in instructions if 'median' in t or 'stays above 50%' in t), None)
                results[case]['browser_readout'] = matched
                if not options.predecessor:
                    expected_phrase = 'stays above 50%' if expected is None else f'median time to the event is {expected} days'
                    assert matched and expected_phrase in matched, (case, matched)
            browser.close()
    if not options.predecessor:
        assert all(row['expected'] == row['native_median'] for row in results.values()), results
    return results


def replay_predictors(options, stage):
    lab = options.root / 'labs/your_question'
    original_config, original_data = lab / 'question.json', lab / 'equipment.csv'
    with original_data.open() as file:
        rows = list(csv.DictReader(file))
    config = json.loads(original_config.read_text())
    for r in rows:
        r['service_metric'] = r[config['duration_col']]
    config['predictors'].append('service_metric')
    altered_csv, altered_config = stage / 'altered.csv', stage / 'altered.json'
    write_csv(altered_csv, rows)
    altered_config.write_text(json.dumps(config))
    records = {}
    for switch in ['-Fit', '-CompareModels']:
        folder = stage / switch[1:]
        healthy = run(study_command(options, original_data, original_config, folder) + [switch])
        if healthy.returncode:
            raise RuntimeError(healthy.stderr)
        before = digest_tree(folder)
        new = stage / (switch[1:] + ' with copy')
        altered = run(study_command(options, altered_csv, altered_config, new) + [switch])
        retry = run(study_command(options, altered_csv, altered_config, folder) + [switch])
        kept = before == digest_tree(folder)
        summary = {'original_exit': healthy.returncode, 'altered_exit': altered.returncode,
                   'new_output_installed': new.exists(), 'attempt_on_existing_exit': retry.returncode,
                   'all_prior_files_preserved': kept, 'prior_files': len(before)}
        if switch == '-Fit':
            def concordance(target):
                with next(target.rglob('model_fit_metadata.csv')).open() as file:
                    return float(next(csv.DictReader(file))['CV_Mean_Concordance'])
            summary['original_concordance'] = concordance(folder)
            if new.exists():
                summary['altered_concordance'] = concordance(new)
        if altered.returncode:
            summary['rejection'] = altered.stderr.splitlines()[0]
        assert retry.returncode and kept
        if not options.predecessor:
            assert altered.returncode and not new.exists() and 'copies' in altered.stderr
        records[switch] = summary
    return records


def replay_aliases(options, stage):
    """The deliberately small files must never reach ingestion on an invalid destination."""
    paths = {key: stage / (key + '.csv') for key in ('training', 'holdout', 'public-endpoints')}
    for name, path in paths.items():
        path.write_text('key,value\n' + name + ',1\n')
    records = []
    for helper, fields in [('day30.py', ['training', 'holdout']),
                           ('day30_25k.py', ['training', 'holdout', 'public-endpoints'])]:
        inputs = [paths[name] for name in fields]
        prefix = [options.python, str(options.root / 'labs/msbf_forecast' / helper)]
        for name in fields:
            prefix.extend(['--' + name, str(paths[name])])
        before = {f.name: fingerprint(f) for f in inputs}
        for name in fields:
            source = paths[name]
            for kind in ('direct', 'relative', 'symlink', 'hardlink'):
                if kind == 'direct':
                    target = source
                elif kind == 'relative':
                    target = os.path.relpath(source)
                else:
                    target = stage / (source.name + helper + '-' + kind)
                    try:
                        if kind == 'symlink':
                            target.symlink_to(source)
                        else:
                            os.link(source, target)
                    except (OSError, NotImplementedError) as e:
                        records.append(dict(helper=helper, source=name, kind=kind, skipped=str(e)))
                        continue
                p = run(prefix + ['--output', str(target)])
                same = {f.name: fingerprint(f) for f in inputs} == before
                expected = 'Report destination refers to an input file' in p.stderr
                assert p.returncode and same and expected, (name, kind, p.stderr)
                records.append(dict(helper=helper, source=name, kind=kind, exit=p.returncode,
                                    destination_rejected_before_ingestion=expected, all_source_hashes_preserved=same))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--python', default=sys.executable)
    parser.add_argument('--pwsh', default='pwsh')
    parser.add_argument('--chromium', help='Optional Chromium executable for a real browser upload and displayed median.')
    parser.add_argument('--predecessor', action='store_true', help='Collect RC3 behavior on the supplied fixtures.')
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    a.root = a.root.resolve()
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        results = {'median': replay_median(a, folder), 'outcome_copy': replay_predictors(a, folder)}
        if not a.predecessor:
            results['report_aliases'] = replay_aliases(a, folder)
    a.output.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
