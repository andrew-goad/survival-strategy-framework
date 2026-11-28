"""Score a second, untouched study with the fixed 750-study day-30 model specification."""
import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from day30 import END, EXPANDED, LANDMARK, build_cohort, read_study, report_destination, score, write_report

PUBLIC_ENDPOINT_SHA = 'cac56271aff85d1c6c73d9082346c1533335902b48e331b3c73c56940ae06d1f'


def reconcile_ending_balances(daily, path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != PUBLIC_ENDPOINT_SHA:
        raise ValueError('Published 25,000-study endpoint file does not match the pilot digest')
    wide = pd.read_csv(path, dtype={'merchant_key': str}).set_index('merchant_key', verify_integrity=True)
    m = {'BASELINE': 'baseline_day120_receivable_usd', 'RECESSION_ENERGY': 'recession_energy_day120_receivable_usd'}
    expected = wide[list(m.values())].rename(columns={col: name for name, col in m.items()})
    expected.columns.name = 'scenario_code'
    expected = expected.stack().sort_index()
    endpoints = daily.loc[daily.monitoring_day_index.eq(END)].copy()
    endpoints['merchant_key'] = endpoints.merchant_application_id.str.extract(r'_(M\d+)_A\d+$', expand=False)
    actual = endpoints.set_index(['merchant_key', 'scenario_code'], verify_integrity=True).receivable_balance_after.sort_index()
    if not actual.index.equals(expected.index) or not np.array_equal(np.rint(100*actual), np.rint(100*expected)):
        raise ValueError('Published and retained day-120 balances disagree in keys or rounded dollar cents')
    return {name: {'paths': len(part), 'positive_receivables': int(part.gt(0).sum())}
            for name, part in actual.groupby(level='scenario_code')}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--training', required=True, type=Path, help='750 DBeaver daily CSV or R26 handoff ZIP')
    p.add_argument('--holdout', required=True, type=Path, help='25,000 AWS GUI daily CSV or capture-inputs ZIP')
    p.add_argument('--public-endpoints', required=True, type=Path, help='Public funded_paths_25000.csv')
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    sources = [args.training, args.holdout, args.public_endpoints]
    output = report_destination(args.output, sources)
    train_daily, train_digest = read_study(args.training, '750 Local DBeaver')
    train, train_population, train_info = build_cohort(train_daily, '750 Local DBeaver')
    daily, digest = read_study(args.holdout, '25000 AWS GUI')
    endpoint_checks = reconcile_ending_balances(daily, args.public_endpoints)
    test, test_population, test_info = build_cohort(daily, '25000 AWS GUI')
    if train_population & test_population or set(train.merchant) & set(test.merchant):
        raise ValueError('Training and second holdout overlap')
    train_info['daily_csv_sha256'] = train_digest
    test_info['daily_csv_sha256'] = digest
    result = {'version': 1, 'scope': 'Second independent synthetic population, same simulator family',
              'train_study': '750 Local DBeaver', 'holdout_study': '25000 AWS GUI', 'landmark_day': LANDMARK,
              'features': EXPANDED, 'train_eval_merchant_overlap': 0,
              'source_campaign_authority': 'CANDIDATE_ONLY_PENDING_INDEPENDENT_AUDIT',
              'public_day120_contractual_receivable_sha256': PUBLIC_ENDPOINT_SHA,
              'public_endpoint_balance_reconciliation': endpoint_checks,
              'inputs': {'750 Local DBeaver': train_info, '25000 AWS GUI': test_info}, 'holdout': score(train, test)}
    write_report(result, output, sources)
    print(f'Verified {len(daily):,} daily records; assessed {len(test):,} landmark paths')


if __name__ == '__main__':
    main()
