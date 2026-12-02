"""
The lifecycle clock.

Turns trade primitives into timestamps (hours from 00:00 on trade date, UK
time) and asks one question per trade and per settlement cycle:

    Is every prerequisite for settlement done before the deadline?

Each trade gets a SLACK value = deadline - ready time. Positive slack means
spare hours; negative slack means the trade fails. The step that finished
last is the trade's CRITICAL PATH - the single thing that would have to get
faster for the trade to settle on time.
"""
import numpy as np
import pandas as pd

import config as C

OPEN_H, CLOSE_H = 8.0, 18.0   # operations team working hours (UK)


def add_working_hours(start, hours):
    """Advance a clock time by `hours` of ops working time (08:00-18:00).
    A break found at 21:00 is not worked on until 08:00 next day."""
    t, left = float(start), float(hours)
    while left > 1e-9:
        day, hod = divmod(t, 24)
        if hod < OPEN_H:
            t = day * 24 + OPEN_H
            continue
        if hod >= CLOSE_H:
            t = (day + 1) * 24 + OPEN_H
            continue
        step = min(left, CLOSE_H - hod)
        t += step
        left -= step
    return t


_add = np.vectorize(add_working_hours, otypes=[float])


def run_clock(df):
    """Return a copy of df with lifecycle timestamps, slack and fail flags."""
    out = df.copy()
    out["alloc_t"] = out.exec_hour + out.client_wait_h + out.alloc_lag_h
    out["confirm_t"] = out.alloc_t + out.confirm_lag_h

    out["auto_affirmed"] = out.auto_draw < out.cp_auto_rate
    manual = _add(out.confirm_t, out.manual_affirm_h)
    out["affirm_t"] = np.where(out.auto_affirmed, out.confirm_t + 0.25, manual)

    has_break = out.break_type != "none"
    # breaks are normally found at affirmation; with intraday matching they
    # are found ~30 minutes after execution (see levers.py)
    early = out.get("match_at_exec", False)
    found_t = np.where(early, out.exec_hour + 0.5, out.affirm_t)
    fixed = np.maximum(_add(found_t, out.break_fix_h), out.affirm_t)
    out["break_clear_t"] = np.where(has_break, fixed, out.affirm_t)

    out["inventory_t"] = np.where(out.short_inventory,
                                  out.exec_hour + out.recall_h, 0.0)

    fx_booked = out.exec_hour + out.fx_book_lag_h
    fx_funds = np.where(fx_booked <= C.FX_CUTOFF_SAME_DAY, 24 + 8.0, 48 + 8.0)
    out["fx_t"] = np.where(out.needs_fx, fx_funds, 0.0)

    comp = out[["break_clear_t", "inventory_t", "fx_t"]]
    out["ready_t"] = comp.max(axis=1)

    # critical path: which step finished last?
    winner = comp.idxmax(axis=1)
    late_alloc = (out.alloc_t - out.exec_hour) > 6
    cause = np.select(
        [winner.eq("inventory_t"), winner.eq("fx_t"),
         has_break & winner.eq("break_clear_t"),
         late_alloc, ~out.auto_affirmed],
        ["Stock not in position", "FX funding late",
         "Break: " + out.break_type.str.replace("_", " "),
         "Late allocation (client time zone)", "Manual affirmation"],
        default="Confirmation timing")
    out["critical_path"] = cause

    for name, days in C.CYCLES.items():
        key = name.replace("+", "")            # T2 / T1
        deadline = days * 24 + C.SETTLEMENT_READY_BY
        out[f"slack_{key}_h"] = (deadline - out.ready_t).round(2)
        fail = out[f"slack_{key}_h"] < 0
        out[f"fail_{key}"] = fail
        days_late = np.ceil(-out[f"slack_{key}_h"].clip(upper=0) / 24).astype(int)
        out[f"cost_{key}_gbp"] = np.where(
            fail,
            out.value_gbp * C.FAIL_COST_BPS_PER_DAY / 1e4 * days_late
            + C.FIXED_COST_PER_FAIL_GBP,
            0.0).round(2)

    # milestone view against the T+1 internal targets
    out["alloc_by_target"] = out.alloc_t <= C.TARGETS_T1["allocation"]
    out["affirm_by_target"] = out.affirm_t <= C.TARGETS_T1["affirmation"]
    return out


def summary(res):
    """Headline numbers for one scenario."""
    n = len(res)
    return {
        "trades": n,
        "fail_rate_T2": res.fail_T2.mean(),
        "fail_rate_T1": res.fail_T1.mean(),
        "fails_T2": int(res.fail_T2.sum()),
        "fails_T1": int(res.fail_T1.sum()),
        "cost_T2_gbp": float(res.cost_T2_gbp.sum()),
        "cost_T1_gbp": float(res.cost_T1_gbp.sum()),
        "affirmed_by_target": res.affirm_by_target.mean(),
        "allocated_by_target": res.alloc_by_target.mean(),
        "value_failing_T1_gbp": float(res.loc[res.fail_T1, "value_gbp"].sum()),
    }
