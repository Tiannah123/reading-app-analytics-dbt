# Reading-app analytics (dbt sample, synthetic data)

A small dbt project showing how I would build trusted metrics for a children's reading-app subscription business: cost per child, the onboarding funnel, retention, and a reconciliation that explains exactly why a quick dashboard and the agreed metric disagree.

**All data is synthetic.** `generate_data.py` creates it. Prices, costs and behaviour are assumptions, not any company's real numbers.

## What's inside
- `models/staging`: cleans the raw app and billing exports. Removes duplicate session rows, flags test accounts, keeps 1+ minute sessions as reading, and converts UTC to Pacific time.
- `models/intermediate`: family access periods (trial, paid, cancelled) and first-week engagement.
- `models/marts`:
  - `fct_monthly_unit_economics`: paying families, MRR, active readers, cost to serve (AI tutor, payments, support, hosting), cost per active reader, gross margin.
  - `fct_onboarding_funnel` and `fct_first_48h_conversion`: trial to paid, and whether reading in the first 48 hours goes with converting.
  - `fct_monthly_plan_retention`: monthly-plan retention curves.
- `models/reconciliation/rpt_active_readers_bridge`: quick dashboard number, then each reason for the gap, then the agreed number.
- `tests/`: the bridge must balance, must match the unit-economics table, and cash must tie to billing events to the cent.

16 data tests; `dbt build` runs 29 steps with 0 failures.

## Run it
```
pip install dbt-duckdb matplotlib python-docx
python generate_data.py
dbt build --profiles-dir .
python build_report.py
```
The SQL uses the same patterns that run on BigQuery: staging, intermediate and mart layers, `qualify`, and source/ref.
