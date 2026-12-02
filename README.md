# Settlement Clock - UK T+1 readiness analyser

**On 11 October 2027 the UK moves from T+2 to T+1 settlement.** Every trade
loses roughly a day of processing time. This project asks the question an
operations team needs answered before that date:

> *If we change nothing, which trades will fail - why - and which fix buys back the most?*

It simulates a UK equities trade book, runs every trade through a
**lifecycle clock** under both settlement cycles, finds the **critical path**
(the last step holding each failing trade back) and tests **improvement
levers** as "what if" scenarios. The output is a ranked readiness roadmap,
written up as a business analyst's gap assessment.

> All trades and firms are synthetic. See [docs/assumptions.md](docs/assumptions.md).

---

## Key findings (baseline run, seed 1519)

| Metric | T+2 | T+1 |
|---|---:|---:|
| Fail rate if nothing changes | 1.9% | **12.9%** |
| Failing trades (60 days, 13,239 trades) | 249 | 1,712 |
| Illustrative cost of fails | £14.1k | £90.6k |
| Trades affirmed by the 23:00 target | 73% | |
| Fail rate with all six fixes | | **5.6%** |

1. **T+1 turns timing into the main risk.** Under T+2, fails mostly come from
   slow-to-fix breaks. Under T+1, *late FX funding*, *manual affirmation* and
   *client allocations from other time zones* take over - problems that were
   hidden by the overnight buffer.
2. **Afternoon trades from overseas clients are the hot spot** - APAC and
   European clients trading after 14:00 UK fail 22-32% of the time.
3. **Fixing one step exposes the next.** FX is the last step for 509 failing
   trades, but booking FX at execution saves only 233 - the rest are also
   late on affirmation or breaks. That is why the levers are tested as a
   combined roadmap, not one at a time.
4. **Three counterparties are RED** (T+1 fail rate above 15%), all with low
   auto-affirmation - the first targets for client outreach.

![Finality curve](images/1_finality_curve.png)

![Critical path](images/2_critical_path.png)

![Lever impact](images/3_lever_impact.png)

![Region x hour](images/4_region_hour_heatmap.png)

Full write-up: **[reports/readiness_memo.md](reports/readiness_memo.md)**

---

## How it works

```
generate_trades.py   ->   clock.py          ->   SQLite views     ->   charts, Power BI tables, memo
(trade primitives)        (timestamps, slack,     (scorecards,          (run.py)
                           critical path,          trends, ageing)
                           fail & cost)
                               ^
                         levers.py ("what if" changes to the primitives)
```

**1. Primitives, not timestamps.** The generator stores *how long* each step
takes (allocation lag, confirmation lag, whether a counterparty auto-affirms,
which break happened, stock recall time, when FX is booked). The clock turns
them into times. Levers change a primitive and re-run the clock, so every
scenario is consistent.

**2. A working-hours clock.** A break found at 21:00 is not touched until
08:00. Client allocations wait for the client's office to open in its own
time zone. This is what makes T+1 hurt more than simple arithmetic suggests.

**3. Slack and critical path.** For each trade:
`slack = settlement deadline - time the last prerequisite finished`.
Negative slack is a fail; the step that finished last is the critical path.

**4. Levers tested**

| Lever | What changes in the model |
|---|---|
| Electronic allocation at execution | no wait for the client office, allocation within ~30 min |
| Auto-affirmation for low-automation counterparties | auto-affirm rate raised to 90% |
| Book FX at execution | FX booked within 30 min, meets the same-day cut-off |
| Intraday matching at execution | breaks found 30 min after execution, not at affirmation |
| SSI validation at onboarding | settlement-instruction breaks prevented |
| Recall lent stock at execution | recall starts 14 hours earlier |

**5. SQL layer** ([sql/views.sql](sql/views.sql)) - counterparty readiness
scorecard with RAG rating and window-function ranking, median slack without a
MEDIAN function, region x hour heat map, break ageing and a 5-day moving
average fail trend.

---

## Run it

```bash
pip install -r requirements.txt
python run.py
python tests/test_clock.py   # checks working-hours logic, T+1 vs T+2, every fail has a cause and cost
```

Change any assumption in [src/config.py](src/config.py) and re-run - every
table, chart and the memo are rebuilt. A GitHub Action re-runs the analysis
on every push so the committed results always match the code.

Power BI: `run.py` writes a star schema into `powerbi/`; measures and page
layout are in [powerbi/measures.dax](powerbi/measures.dax) and
[powerbi/dashboard_spec.md](powerbi/dashboard_spec.md).

## Project structure

```
run.py                      # runs everything
src/config.py               # every assumption in one place
src/generate_trades.py      # synthetic trade book (primitives)
src/clock.py                # lifecycle clock, slack, critical path, cost
src/levers.py               # what-if scenarios
sql/views.sql               # SQLite analysis views
reports/readiness_memo.md   # gap assessment (generated)
outputs/                    # view results as CSV (generated)
images/                     # charts (generated)
powerbi/                    # star schema, DAX measures, dashboard spec
docs/assumptions.md         # assumptions, sources, limitations
docs/agile/                 # backlog, user stories with acceptance criteria, sprints, Jira import
tests/test_clock.py         # unit tests
```

## How it was delivered

Two one-week Agile sprints: sprint 1 built and validated the current-state clock, sprint 2
tested the target-state levers and produced the reporting. The backlog, acceptance criteria
and definition of done are in [docs/agile/backlog.md](docs/agile/backlog.md).

## With real data, I would

1. Load 3 months of real lifecycle timestamps instead of the generator.
2. Calibrate lags per counterparty and fit the break-fix times by break type.
3. Track the finality curve weekly against the T+1 deadline as the readiness KPI.

## Related

This builds on my [trade-reconciliation-sql](https://github.com/caniket1519/trade-reconciliation-sql)
project - the same eight break types, now placed on a settlement clock - and on
three years running month-end billing reconciliation for 70+ vendors at Euro Cab Services.

---

*Built by Aniket Chavan with AI-assisted coding (Claude).*
