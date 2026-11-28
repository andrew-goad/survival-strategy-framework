-- DBeaver named parameter: select one retained module1_run_id per export.
-- Run once per independent synthetic campaign database and save each result as UTF-8 CSV.
SELECT
    module1_run_id,
    scenario_code,
    merchant_application_id,
    synthetic_advance_id,
    monitoring_day_index,
    monitoring_date,
    source_eligible_pos_sales,
    actual_remittance_amount,
    receivable_balance_after,
    CASE WHEN paid_off_flag THEN 't' ELSE 'f' END AS paid_off_flag
FROM msbf_m2.advance_daily_remittance_monitoring
WHERE module1_run_id = :module1_run_id
ORDER BY scenario_code, merchant_application_id, synthetic_advance_id, monitoring_day_index;
