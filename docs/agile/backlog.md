# Agile delivery: backlog, sprints and definition of done

Run as two one-week sprints on a Jira Scrum board (import `jira_import.csv`).
Product owner (role-played): Head of Post-Trade Operations at a fictional UK broker.

## Problem statement
"The UK moves to T+1 settlement on 11 October 2027. If we change nothing, how many trades
fail, why, and which process change buys back the most?"

## Epics
| Epic | Goal |
|---|---|
| E1 Current state | A trade book and lifecycle clock that reproduce today's T+2 performance |
| E2 Gap analysis | T+1 fail rate, critical-path cause and cost for every trade |
| E3 Target state | Six process levers tested alone and combined |
| E4 Reporting | SQL views, Power BI model, readiness memo for the steering committee |

## User stories (with acceptance criteria)
| ID | Story | Acceptance criteria | Pts | Sprint |
|---|---|---|---|---|
| T1-1 | As an ops manager, I want a realistic trade book (clients in 4 regions, 12 counterparties) | 60 business days; every field documented in assumptions.md | 3 | 1 |
| T1-2 | As an analyst, I want each trade's lifecycle timed in working hours | Breaks found after 18:00 wait until 08:00; unit-tested | 5 | 1 |
| T1-3 | As an ops manager, I want the T+2 fail rate to look like today | T+2 fail rate under 2.5% | 2 | 1 |
| T1-4 | As a change lead, I want the T+1 fail rate and the critical-path step for every failing trade | Every fail has one cause and a cost; T+1 never beats T+2 | 5 | 1 |
| T1-5 | As a change lead, I want each lever tested as a what-if on the same trades | Six levers + combined run; fails avoided and cost avoided reported | 5 | 2 |
| T1-6 | As a relationship manager, I want a counterparty scorecard with RAG status | SQL view: median affirmation time, auto-affirm rate, T+1 fail rate, RAG | 3 | 2 |
| T1-7 | As an ops lead, I want a region × hour heatmap of fails | Shows where afternoon overseas trades fail | 2 | 2 |
| T1-8 | As a steering committee member, I want a one-page readiness memo | States gap, ranked roadmap, caveats | 2 | 2 |
| T1-9 | As a BI developer, I want a Power BI star schema and DAX measures | fact_trades + dims + measures.dax + page spec | 3 | 2 |

## Definition of done
- `python run.py` rebuilds every output from scratch; `python tests/test_clock.py` passes.
- Every number in the README and memo comes from a generated file.
- Assumptions written down; story moved to Done on the board with a comment.
