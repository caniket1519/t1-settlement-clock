# T+1 Readiness Gap Assessment

*Synthetic UK equities trade book - all firms and figures are simulated. Assumptions are listed in `docs/assumptions.md`.*

## 1. Summary

- Across **13,239 simulated trades**, the fail rate rises from **1.9% under T+2** to **12.9% under T+1** if processes stay as they are.
- Illustrative cost of fails rises from **£14,105** to **£90,634** for the period; trades worth **£71.3m** would miss settlement.
- Only **73%** of trades are affirmed by the 23:00 T+1 target today.
- Applying all 6 fixes together cuts the T+1 fail rate to **5.6%**.

## 2. Where the new fails come from

| Last step to finish (critical path) | Fails T+2 | Fails T+1 | Share of T+1 fails |
|---|---:|---:|---:|
| FX funding late | 0 | 509 | 29.7% |
| Manual affirmation | 7 | 250 | 14.6% |
| Stock not in position | 39 | 205 | 12.0% |
| Late allocation (client time zone) | 6 | 132 | 7.7% |
| Break: ssi mismatch | 76 | 113 | 6.6% |
| Break: commission mismatch | 9 | 106 | 6.2% |
| Break: missing trade | 63 | 89 | 5.2% |
| Break: settle date mismatch | 17 | 84 | 4.9% |
| Break: price mismatch | 7 | 75 | 4.4% |
| Break: quantity mismatch | 4 | 67 | 3.9% |
| Break: counterparty mismatch | 14 | 56 | 3.3% |
| Break: duplicate booking | 7 | 26 | 1.5% |

Under T+2 most fails come from breaks that take more than a day to fix. Under T+1 the overnight buffer disappears, so timing problems - late FX, manual affirmation and client allocations from other time zones - become the largest sources of fails.

## 3. Counterparty readiness

- **RED** (T+1 fail rate 15%+): Sapphire Bay Funds, Fenland Investment Mgmt, Orient Pearl Securities
- **AMBER** (12-15%): Lagan Street Partners, Hudson Quay Trading, Gannet Global Markets, Meridian Custody, Thistle Asset Services

Full scorecard: `outputs/v_counterparty_scorecard.csv`.

## 4. Recommended roadmap (ranked by fails avoided)

| # | Fix | T+1 fails avoided | Cost avoided |
|---|---|---:|---:|
| 1 | Electronic allocation at execution | 321 | £16,947 |
| 2 | Auto-affirmation for low-automation counterparties | 292 | £15,538 |
| 3 | Book FX at execution | 233 | £11,869 |
| 4 | Intraday matching at execution | 190 | £10,294 |
| 5 | SSI validation at onboarding | 104 | £6,041 |
| 6 | Recall lent stock at execution | 87 | £5,140 |
| | **All combined** | **969** | **£51,726** |

## 5. Next steps

1. Replace synthetic data with 3 months of real trade lifecycle timestamps.
2. Agree milestone targets (allocation, affirmation) with front office and clients.
3. Start counterparty outreach with RED counterparties first.
4. Track the finality curve weekly until it meets the T+1 deadline target.
