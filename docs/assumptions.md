# Assumptions and limitations

This is a **simulation**, not a forecast. The trade book, counterparties and
every rate below are synthetic and set in `src/config.py`. The value of the
model is the *method*: once real lifecycle timestamps are loaded, the same
clock, critical-path and lever logic apply unchanged.

## Market facts the model is built around

| Fact | Source |
|---|---|
| The UK moves from T+2 to T+1 settlement for securities trades on 11 October 2027 | FCA, "About T+1 settlement"; HM Treasury policy paper "Accelerated Settlement (T+1)" |
| The EU moves on the same date | FCA, "About T+1 settlement" |
| After the US move to T+1 (May 2024) the industry affirmation rate by 9 pm on T rose from 88.39% to 94.80% (April 2026) while fail rates stayed around 2-3% | DTCC, "Equities by the Numbers" |
| Top reasons for settlement fails: lack of securities, instruction issues, lack of cash | SWIFT, "T+1 one year on" |

## Modelling assumptions

| Area | Assumption | Why it matters |
|---|---|---|
| Time | All clocks in UK hours from 00:00 on trade date; business days only, no holidays | Keeps the logic readable; holidays would add fails |
| Deadline | All prerequisites must be complete by 12:00 on settlement date | A simplification of real CSD settlement windows |
| Milestones | Allocation target 19:00 T, affirmation target 23:00 T | Illustrative internal targets; check the Accelerated Settlement Taskforce report for the official recommendations |
| Ops hours | Breaks are worked 08:00-18:00 UK only | Breaks found in the evening wait until morning |
| Client allocation | Needs the client office to be open (08:00-18:00 local) unless automated | Drives the time-zone effect |
| Manual affirmation | Done in working hours with a median of 2 hours | Auto-affirmed trades take 15 minutes |
| FX | 35% of non-GBP client purchases need FX; FX booked after 16:00 on T funds a day later | Simplified version of real FX cut-offs |
| Inventory | 3.5% of sells need stock recalled, taking 20-52 hours | Lending recalls are a classic T+1 problem |
| Cost | 1.5 bp of trade value per day late + £45 fixed handling cost | Illustrative only - real costs depend on penalties, funding and buy-ins |
| Baseline | "Nothing changes" - today's T+2 processes run on a T+1 timetable | This is a stress view; real firms prepare, which is why the US fail rate stayed low |

## Limitations

- One trade has at most one break; real trades can have several.
- No partial settlement, netting, shaping or securities lending fees.
- Counterparty behaviour is fixed over the period (no learning effect).
- The levers assume full adoption; real roll-outs are gradual.
