"""
Improvement levers: counterfactual "what if" scenarios.

Each lever changes the trade PRIMITIVES (not the results) and the lifecycle
clock is re-run. Comparing fails and cost against the baseline shows which
fix buys the most T+1 readiness - the output an operations head actually
needs to prioritise a change budget.
"""
import numpy as np

import config as C
from clock import run_clock, summary


def lever_auto_affirm(df):
    """Onboard low-automation counterparties to central matching /
    auto-affirmation (raise them to the target rate)."""
    d = df.copy()
    d["cp_auto_rate"] = np.maximum(d.cp_auto_rate, C.LEVER_AUTO_AFFIRM_TARGET)
    return d


def lever_ssi_validation(df):
    """Validate standing settlement instructions at onboarding and on every
    change, so SSI mismatches are prevented rather than fixed."""
    d = df.copy()
    m = d.break_type == "ssi_mismatch"
    d.loc[m, "break_type"] = "none"
    d.loc[m, "break_fix_h"] = 0.0
    return d


def lever_fast_allocation(df):
    """Clients allocate electronically at execution (no wait for the
    client's office to open)."""
    d = df.copy()
    d["client_wait_h"] = 0.0
    d["alloc_lag_h"] = np.minimum(d.alloc_lag_h, C.LEVER_ALLOC_LAG_MEDIAN)
    return d


def lever_fx_at_execution(df):
    """Book the FX leg at execution so funding meets the same-day cut-off."""
    d = df.copy()
    d["fx_book_lag_h"] = np.minimum(d.fx_book_lag_h, 0.5)
    return d


def lever_early_recall(df):
    """Recall lent stock at execution instead of the next morning."""
    d = df.copy()
    d["recall_h"] = np.where(d.short_inventory,
                             np.maximum(d.recall_h - C.LEVER_RECALL_EARLY_HOURS, 4),
                             0.0)
    return d


def lever_intraday_matching(df):
    """Match trade details against the counterparty within minutes of
    execution, so breaks are found and fixed on T instead of at affirmation."""
    d = df.copy()
    d["match_at_exec"] = True
    return d


LEVERS = {
    "Auto-affirmation for low-automation counterparties": lever_auto_affirm,
    "SSI validation at onboarding": lever_ssi_validation,
    "Electronic allocation at execution": lever_fast_allocation,
    "Book FX at execution": lever_fx_at_execution,
    "Recall lent stock at execution": lever_early_recall,
    "Intraday matching at execution": lever_intraday_matching,
}


def run_levers(base_df):
    base = summary(run_clock(base_df))
    rows = []
    for name, fn in LEVERS.items():
        s = summary(run_clock(fn(base_df)))
        rows.append({
            "lever": name,
            "fails_T1": s["fails_T1"],
            "fails_avoided": base["fails_T1"] - s["fails_T1"],
            "cost_avoided_gbp": round(base["cost_T1_gbp"] - s["cost_T1_gbp"], 2),
            "fail_rate_T1": s["fail_rate_T1"],
        })
    # all levers together
    all_df = base_df
    for fn in LEVERS.values():
        all_df = fn(all_df)
    s = summary(run_clock(all_df))
    rows.append({
        "lever": "ALL levers combined",
        "fails_T1": s["fails_T1"],
        "fails_avoided": base["fails_T1"] - s["fails_T1"],
        "cost_avoided_gbp": round(base["cost_T1_gbp"] - s["cost_T1_gbp"], 2),
        "fail_rate_T1": s["fail_rate_T1"],
    })
    import pandas as pd
    return pd.DataFrame(rows).sort_values(
        ["lever"], key=lambda c: c.eq("ALL levers combined")).reset_index(drop=True), base
