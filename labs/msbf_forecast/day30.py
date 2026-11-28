"""Day-30 landmark forecast on retained, complete 120-day synthetic monitoring exports."""
import argparse
import hashlib
from contextlib import ExitStack
import json
from pathlib import Path
import re
import tempfile
from zipfile import ZipFile

from lifelines import CoxPHFitter, KaplanMeierFitter
from sklearn.isotonic import IsotonicRegression
import numpy as np
import pandas as pd

LANDMARK = 30
END = 120
HORIZONS = (60, 90)
SOURCE_FIELDS = ['module1_run_id', 'scenario_code', 'merchant_application_id', 'synthetic_advance_id',
                 'monitoring_day_index', 'monitoring_date', 'source_eligible_pos_sales',
                 'actual_remittance_amount', 'receivable_balance_after', 'paid_off_flag']
KEY = SOURCE_FIELDS[:4]
BASE = ['log_remaining_pace_days']
EXPANDED = BASE + ['recent_remittance_trend', 'sales_variability']
STUDIES = {
    '750 Local DBeaver': ('carrier/raw/r26/m2_5_r26.csv', '6af0e3adc50ff7ea4b1dbd6288816dfa9ffe78b232a5e729ce01e981e0d8a307', 130, 103),
    '25000 AWS GUI': ('R1FactDailyMonitoring.csv', '55cb4b80440ce6d6586e8b871057d313f71623cbced750cfc01845ff92083355', 4342, 3337),
    '2500 AWS PowerShell': ('MSBF2500_R1/binding/raw_staging/raw/r26/m2_5_r26.csv', '72b3acc529923ebf06647f05471fbfb8b94852ba4d255a466004b7cd39a7c6ea', 429, 329),
}


def read_study(path, name, *, custom=False):
    member, expected_sha = (None, None) if custom else STUDIES[name][:2]
    with ExitStack() as stack:
        if path.suffix.lower() == '.zip':
            if custom:
                raise ValueError('For a new study, supply the extracted daily CSV')
            archive = stack.enter_context(ZipFile(path))
            stream = stack.enter_context(archive.open(member))
        else:
            stream = stack.enter_context(path.open('rb'))
        fingerprint = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            fingerprint.update(chunk)
        digest = fingerprint.hexdigest()
        if expected_sha and digest != expected_sha:
            raise ValueError(f'{name}: expected the pilot input digest {expected_sha}; got {digest}')
        stream.seek(0)
        frame = pd.read_csv(stream, usecols=SOURCE_FIELDS, dtype={'paid_off_flag': str})
    if frame.isna().any().any() or frame.duplicated(KEY + ['monitoring_day_index']).any():
        raise ValueError(f'{name}: missing fields or duplicate path-days')
    value_cols = ['source_eligible_pos_sales', 'actual_remittance_amount', 'receivable_balance_after']
    if not np.isfinite(frame[value_cols]).all().all() or frame[value_cols].lt(0).any().any():
        raise ValueError(f'{name}: invalid monetary value')
    if not frame.paid_off_flag.isin(['t', 'f']).all() or not frame.paid_off_flag.eq('t').equals(frame.receivable_balance_after.eq(0)):
        raise ValueError(f'{name}: payoff flag and contractual balance disagree')
    frame['monitoring_date'] = pd.to_datetime(frame.monitoring_date, errors='raise')
    return frame, digest


def features_at_landmark(early):
    if list(early.monitoring_day_index) != list(range(1, LANDMARK + 1)):
        raise ValueError('Expected only days 1 through 30')
    balance = early.receivable_balance_after.iloc[-1]
    remittance = early.actual_remittance_amount
    sales = early.source_eligible_pos_sales
    # A $1 denominator floor keeps zero sales or collections computable in these dollar exports.
    remaining_pace_days = balance / max(remittance.mean(), 1.0)
    return {
        'remaining_pace_days': remaining_pace_days,
        'log_remaining_pace_days': np.log1p(remaining_pace_days),
        'recent_remittance_trend': np.log((remittance.iloc[-7:].mean() + 1.0) / (remittance.iloc[:-7].mean() + 1.0)),
        'sales_variability': sales.std(ddof=0) / max(sales.mean(), 1.0),
    }


def build_cohort(frame, name, *, custom=False):
    eligible = []
    all_merchants = set()
    population_ids = set()
    paths = frame.groupby(KEY, sort=True)
    date_limits = [frame.monitoring_date.min().date().isoformat(), frame.monitoring_date.max().date().isoformat()]
    for (_, scenario, application, _), block in paths:
        match = re.fullmatch(r'(.+)_M(\d+)_A\d+', application)
        if match is None:
            raise ValueError(f'Unexpected application key: {application}')
        population, merchant_index = match.groups()
        merchant = population + '_M' + merchant_index
        all_merchants.add(merchant)
        population_ids.add(population)
        block = block.sort_values('monitoring_day_index')
        if list(block.monitoring_day_index) != list(range(1, END + 1)) or not block.monitoring_date.diff().iloc[1:].eq(pd.Timedelta(days=1)).all():
            raise ValueError(f'{name}: incomplete daily path')
        paid = block.receivable_balance_after.eq(0).to_numpy()
        if np.any(paid[:-1] & ~paid[1:]):
            raise ValueError(f'{name}: reopened zero balance requires a separate event definition')
        early = block.loc[block.monitoring_day_index <= LANDMARK]
        if early.receivable_balance_after.iloc[-1] == 0:
            continue
        features = features_at_landmark(early)
        event_day = int(block.loc[paid, 'monitoring_day_index'].iloc[0]) if paid.any() else END
        eligible.append({'merchant': merchant, 'scenario': scenario, 'duration': event_day-LANDMARK,
                         'event': bool(paid.any()), **features})
    expected_counts = STUDIES[name][2:] if not custom else None
    if frame.module1_run_id.nunique() != 1 or len(population_ids) != 1 or (expected_counts and (len(paths), len(all_merchants)) != expected_counts):
        raise ValueError(f'{name}: study population does not reconcile')
    if not eligible:
        raise ValueError(f'{name}: no funded paths remain outstanding after day 30')
    data = pd.DataFrame(eligible)
    inventory = {'raw_path_days': len(frame), 'funded_paths': len(paths), 'funded_merchants': len(all_merchants),
                 'eligible_paths': len(data), 'eligible_merchants': data.merchant.nunique(), 'already_paid_by_day30': len(paths)-len(data),
                 'paid_by_day120_among_eligible': int(data.event.sum()), 'censored_day120_among_eligible': int((~data.event).sum()),
                 'observed_calendar_dates': date_limits, 'eligible_paths_by_scenario': data.scenario.value_counts().to_dict()}
    return data, population_ids, inventory


def bootstrap_difference(truth, rich, reference, merchants):
    # Resample holdout merchants, keeping their scenario paths together. Fixed trained fits.
    groups, membership = np.unique(merchants, return_inverse=True)
    sizes = np.bincount(membership)
    group_delta = np.bincount(membership, weights=np.square(truth-rich)-np.square(truth-reference))
    rng = np.random.default_rng(771)
    draws = rng.integers(len(groups), size=(2000, len(groups)))
    deltas = group_delta[draws].sum(axis=1) / sizes[draws].sum(axis=1)
    return [round(float(x), 6) for x in np.quantile(deltas, [.025, .975])]


def score(train, test):
    when = np.array(HORIZONS) - LANDMARK
    km = KaplanMeierFitter().fit(train.duration, train.event)
    prediction = {'training_km': np.tile(1-km.predict(when).to_numpy(), (len(test), 1))}
    # Calibrate the physical pace at each horizon using only observable training labels.
    # Use remaining days in the original units, since isotonic interpolation uses feature distances.
    train_pace = train.remaining_pace_days
    test_pace = test.remaining_pace_days
    calibrated = []
    for horizon in when:
        observed = (train.event & train.duration.le(horizon)).to_numpy(dtype=float)
        if np.unique(observed).size < 2:
            raise ValueError('Training must contain observed payoff and nonpayoff at each evaluation horizon')
        calibrator = IsotonicRegression(increasing=False, out_of_bounds='clip').fit(train_pace, observed)
        calibrated.append(calibrator.predict(test_pace))
    prediction['calibrated_pace'] = np.column_stack(calibrated)
    for name, fields in [('pace_cox', BASE), ('pace_trend_variability_cox', EXPANDED)]:
        model = CoxPHFitter(penalizer=0.1).fit(train[fields+['duration','event']], 'duration', 'event')
        prediction[name] = 1-model.predict_survival_function(test[fields], times=when).to_numpy().T
    scores = {}
    for i, horizon in enumerate(HORIZONS):
        actual = (test.event & test.duration.le(horizon-LANDMARK)).to_numpy(dtype=float)
        metrics = {}
        for name, estimates in prediction.items():
            if np.any(~np.isfinite(estimates)) or np.any(np.diff(estimates, axis=1) < -1e-10) or estimates.min()<0 or estimates.max()>1:
                raise ValueError(f'Invalid probabilities for {name}')
            p = estimates[:, i]
            metrics[name] = {'mean_predicted_payoff': round(float(p.mean()),6),
                             'brier': round(float(np.mean(np.square(actual-p))),6)}
        rich = prediction['pace_trend_variability_cox'][:, i]
        reference = prediction['pace_cox'][:, i]
        calibrated_pace = prediction['calibrated_pace'][:, i]
        strata = {}
        for scenario in sorted(test.scenario.unique()):
            mask = test.scenario.eq(scenario).to_numpy()
            strata[scenario] = {'paths': int(mask.sum()), 'observed_payoff': round(float(actual[mask].mean()),6),
                                'mean_expanded_prediction': round(float(rich[mask].mean()),6),
                                'mean_calibrated_pace_prediction': round(float(calibrated_pace[mask].mean()),6)}
        scores[str(horizon)] = {'observed_paid': int(actual.sum()), 'fully_observed_n': len(test),
                                'observed_payoff': round(float(actual.mean()),6), 'models': metrics,
                                'expanded_minus_pace_brier': round(float(np.mean((actual-rich)**2 - (actual-reference)**2)),6),
                                'expanded_minus_pace_brier_95pct_merchant_bootstrap': bootstrap_difference(actual, rich, reference, test.merchant),
                                'expanded_minus_calibrated_pace_brier': round(float(np.mean((actual-rich)**2 - (actual-calibrated_pace)**2)),6),
                                'expanded_minus_calibrated_pace_brier_95pct_merchant_bootstrap': bootstrap_difference(actual, rich, calibrated_pace, test.merchant),
                                'by_scenario': strata}
    return scores


def report_destination(output, sources):
    """Prevent a report from replacing any ledger, ZIP or reconciliation input."""
    target = output.resolve()
    for source in sources:
        if target == source.resolve() or (target.exists() and source.exists() and target.samefile(source)):
            raise ValueError(f'Report destination refers to an input file: {source}')
    return target


def write_report(result, output, sources):
    target = report_destination(output, sources)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as staged:
        staged_path = Path(staged.name)
    try:
        staged_path.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n', encoding='utf-8')
        report_destination(target, sources)
        staged_path.replace(target)
    finally:
        staged_path.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--training', required=True, type=Path, help='Original 750 DBeaver daily CSV or R26 handoff ZIP')
    p.add_argument('--holdout', required=True, type=Path, help='Original 2,500 AWS daily CSV or review-prep ZIP')
    p.add_argument('--new-studies', action='store_true', help='Evaluate two independent, compatible CSV exports as a new study')
    p.add_argument('--output', required=True, type=Path, help='Aggregate JSON receipt')
    args = p.parse_args()
    sources = [args.training, args.holdout]
    output = report_destination(args.output, sources)
    datasets, populations, inventory = [], [], {}
    names = ('New training study', 'New holdout study') if args.new_studies else ('750 Local DBeaver', '2500 AWS PowerShell')
    for name, source in zip(names, [args.training, args.holdout]):
        daily, digest = read_study(source, name, custom=args.new_studies)
        cohort, population, info = build_cohort(daily, name, custom=args.new_studies)
        info['daily_csv_sha256'] = digest
        datasets.append(cohort)
        populations.append(population)
        inventory[name] = info
    train, test = datasets
    if not populations[0].isdisjoint(populations[1]) or set(train.merchant).intersection(test.merchant):
        raise ValueError('Training and evaluation population or merchant overlap')
    scope = 'New compatible synthetic studies, operator supplied' if args.new_studies else 'Private aggregate feasibility study of synthetic advances'
    result = {'version': 1, 'scope': scope,
              'train_study': names[0], 'holdout_study': names[1], 'landmark_day': LANDMARK,
              'features': EXPANDED, 'train_eval_merchant_overlap': 0, 'inputs': inventory, 'holdout': score(train, test)}
    write_report(result, output, sources)
    print(f'Completed day-30 study on {len(train)} training and {len(test)} held-out eligible paths')


if __name__ == '__main__':
    main()
