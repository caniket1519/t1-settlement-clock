"""Sanity checks for the lifecycle clock. Run: python tests/test_clock.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from clock import add_working_hours, run_clock
from generate_trades import generate


def test_working_hours_skip_the_night():
    # a 2-hour fix found at 21:00 is done at 10:00 next day, not 23:00
    assert add_working_hours(21.0, 2.0) == 24 + 10.0


def test_working_hours_inside_the_day():
    assert add_working_hours(9.0, 3.0) == 12.0


def test_t1_never_beats_t2():
    r = run_clock(generate())
    assert r.fail_T1.mean() >= r.fail_T2.mean()
    assert ((r.slack_T2_h - r.slack_T1_h) - 24).abs().max() < 0.02   # T+1 loses exactly one day


def test_every_fail_has_a_cause_and_a_cost():
    r = run_clock(generate())
    f = r[r.fail_T1]
    assert f.critical_path.notna().all() and (f.cost_T1_gbp > 0).all()
    assert (r.loc[~r.fail_T1, "cost_T1_gbp"] == 0).all()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
