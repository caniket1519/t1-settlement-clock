# Power BI dashboard - build spec

Run `python run.py` first; it writes `fact_trades.csv`, `dim_counterparty.csv`
and `scenario_levers.csv` into this folder. Measures are in `measures.dax`.

## Page 1 - Readiness overview
- KPI cards: Trades, Fail % T+2, Fail % T+1, Fail Cost T+1, Affirmed by 23:00 %
- Line chart: finality curve (Ready by Hour %, Hours 0-80) with constant lines at 36 (T+1) and 60 (T+2)
- Clustered bar: Fails T+2 vs Fails T+1 by `critical_path`

## Page 2 - Counterparty scorecard
- Table: counterparty, auto_affirm_rate, Affirmed by 23:00 %, Fail % T+2, Fail % T+1, Median Slack T+1, Readiness RAG
- Conditional formatting on Readiness RAG (red / amber / green)
- Slicer: client_region

## Page 3 - When and where
- Matrix heat map: client_region (rows) x exec_hour (columns), value Fail % T+1, colour scale
- Line chart: daily Fail % T+1

## Page 4 - Roadmap
- Bar chart from `scenario_levers`: lever vs fails_avoided, tooltip cost_avoided_gbp
- Card: fail rate after all levers combined
