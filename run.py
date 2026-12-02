"""
Settlement Clock - run the whole analysis.

    python run.py

1. generate a synthetic trade book            (src/generate_trades.py)
2. run the lifecycle clock under T+2 and T+1  (src/clock.py)
3. load results into SQLite and run the views (sql/views.sql)
4. test improvement levers                    (src/levers.py)
5. write charts, Power BI tables and the readiness memo
"""
import os
import sqlite3
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))
import config as C                       # noqa: E402
from generate_trades import generate     # noqa: E402
from clock import run_clock, summary     # noqa: E402
from levers import run_levers            # noqa: E402

OUT = os.path.join(HERE, "outputs")
IMG = os.path.join(HERE, "images")
PBI = os.path.join(HERE, "powerbi")
for p in (OUT, IMG, PBI, os.path.join(HERE, "data")):
    os.makedirs(p, exist_ok=True)

NAVY, TEAL, CORAL, GREY = "#1f3a5f", "#2a9d8f", "#e76f51", "#8d99ae"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, name), dpi=110)
    plt.close(fig)


def main():
    raw = generate()
    res = run_clock(raw)
    head = summary(res)
    levers, _ = run_levers(raw)

    # ---------- SQLite + views ----------
    db = os.path.join(OUT, "settlement_clock.db")
    if os.path.exists(db):
        os.remove(db)
    con = sqlite3.connect(db)
    res.assign(trade_date=res.trade_date.astype(str)).to_sql("trades", con, index=False)
    levers.to_sql("levers", con, index=False)
    con.executescript(open(os.path.join(HERE, "sql", "views.sql")).read())
    views = {v: pd.read_sql(f"SELECT * FROM {v}", con) for v in (
        "v_headline", "v_critical_path", "v_counterparty_scorecard",
        "v_region_hour", "v_break_ageing", "v_daily_trend")}
    con.close()
    for v, df in views.items():
        df.to_csv(os.path.join(OUT, f"{v}.csv"), index=False)
    levers.to_csv(os.path.join(OUT, "levers.csv"), index=False)
    res.to_csv(os.path.join(OUT, "trades_full.csv"), index=False)
    res.head(1000).to_csv(os.path.join(HERE, "data", "trades_sample.csv"), index=False)

    # ---------- Chart 1: finality curve ----------
    fig, ax = plt.subplots(figsize=(8, 4.2))
    hrs = np.linspace(0, 80, 400)
    ready = np.sort(res.ready_t.values)
    pct = np.searchsorted(ready, hrs, side="right") / len(ready) * 100
    ax.plot(hrs, pct, color=NAVY, lw=2.2, label="Trades with every step complete")
    for cyc, days, col in (("T+1", 1, CORAL), ("T+2", 2, GREY)):
        dl = days * 24 + C.SETTLEMENT_READY_BY
        share = (res.ready_t <= dl).mean() * 100
        ax.axvline(dl, color=col, ls="--", lw=1.5)
        ax.annotate(f"{cyc} deadline\n{share:.1f}% ready", (dl, share),
                    xytext=(dl + 1.5, share - 22), color=col, fontsize=9,
                    arrowprops=dict(arrowstyle="->", color=col))
    ax.set_xlabel("Hours after 00:00 on trade date (UK time)")
    ax.set_ylabel("% of trades ready to settle")
    ax.set_title("Finality curve: how many trades are ready in time?")
    ax.set_ylim(0, 101)
    ax.set_xticks(range(0, 81, 12))
    ax.legend(loc="lower right", frameon=False)
    save(fig, "1_finality_curve.png")

    # ---------- Chart 2: critical path of fails ----------
    cp = views["v_critical_path"].sort_values("fails_T1")
    fig, ax = plt.subplots(figsize=(8, 4.6))
    y = np.arange(len(cp))
    ax.barh(y + 0.2, cp.fails_T1, 0.4, color=CORAL, label="Fails under T+1")
    ax.barh(y - 0.2, cp.fails_T2, 0.4, color=GREY, label="Fails under T+2")
    ax.set_yticks(y)
    ax.set_yticklabels(cp.critical_path)
    ax.set_xlabel("Failing trades in the simulated period")
    ax.set_title("What holds failing trades back? (last step to finish)")
    ax.legend(frameon=False, loc="lower right")
    save(fig, "2_critical_path.png")

    # ---------- Chart 3: lever impact ----------
    lv = levers[levers.lever != "ALL levers combined"].sort_values("fails_avoided")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(lv.lever, lv.fails_avoided, color=TEAL)
    for i, (f, c) in enumerate(zip(lv.fails_avoided, lv.cost_avoided_gbp)):
        ax.text(f + 3, i, f"{f} fails  |  £{c:,.0f}", va="center", fontsize=9)
    allrow = levers[levers.lever == "ALL levers combined"].iloc[0]
    ax.set_title(f"T+1 fails avoided by each fix  (all combined: "
                 f"{head['fail_rate_T1']*100:.1f}% -> {allrow.fail_rate_T1*100:.1f}%)")
    ax.set_xlabel("Fails avoided vs doing nothing")
    ax.set_xlim(0, lv.fails_avoided.max() * 1.45)
    save(fig, "3_lever_impact.png")

    # ---------- Chart 4: region x hour heat map ----------
    rh = views["v_region_hour"].pivot(index="client_region", columns="exec_hour",
                                      values="fail_pct_T1").reindex(list(C.CLIENT_REGIONS))
    fig, ax = plt.subplots(figsize=(8, 3))
    im = ax.imshow(rh.values, cmap="OrRd", aspect="auto")
    ax.set_xticks(range(len(rh.columns)))
    ax.set_xticklabels([f"{h:02d}:00" for h in rh.columns])
    ax.set_yticks(range(len(rh.index)))
    ax.set_yticklabels(rh.index)
    for i in range(rh.shape[0]):
        for j in range(rh.shape[1]):
            v = rh.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8,
                        color="white" if v > np.nanmax(rh.values) * 0.6 else "black")
    ax.set_title("T+1 fail rate (%) by client region and execution hour (UK)")
    fig.colorbar(im, ax=ax, fraction=0.025)
    save(fig, "4_region_hour_heatmap.png")

    # ---------- Power BI tables ----------
    fact_cols = ["trade_id", "trade_date", "exec_hour", "client_region", "counterparty",
                 "side", "value_gbp", "break_type", "short_inventory", "needs_fx",
                 "auto_affirmed", "alloc_t", "affirm_t", "ready_t", "slack_T2_h",
                 "slack_T1_h", "fail_T2", "fail_T1", "cost_T2_gbp", "cost_T1_gbp",
                 "critical_path", "alloc_by_target", "affirm_by_target"]
    res[fact_cols].to_csv(os.path.join(PBI, "fact_trades.csv"), index=False)
    pd.DataFrame(C.COUNTERPARTIES, columns=["counterparty", "auto_affirm_rate",
                                            "ssi_quality", "weight"]).drop(columns="weight") \
        .to_csv(os.path.join(PBI, "dim_counterparty.csv"), index=False)
    levers.to_csv(os.path.join(PBI, "scenario_levers.csv"), index=False)

    # ---------- Readiness memo ----------
    write_memo(head, views, levers)
    print("Done:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in head.items()})


def write_memo(h, v, lv):
    cp = v["v_critical_path"]
    sc = v["v_counterparty_scorecard"]
    allrow = lv[lv.lever == "ALL levers combined"].iloc[0]
    top = lv[lv.lever != "ALL levers combined"].sort_values("fails_avoided", ascending=False)
    red = sc[sc.readiness_rag == "RED"].counterparty.tolist()
    amber = sc[sc.readiness_rag == "AMBER"].counterparty.tolist()
    lines = [
        "# T+1 Readiness Gap Assessment",
        "",
        "*Synthetic UK equities trade book - all firms and figures are simulated. "
        "Assumptions are listed in `docs/assumptions.md`.*",
        "",
        "## 1. Summary",
        "",
        f"- Across **{h['trades']:,} simulated trades**, the fail rate rises from "
        f"**{h['fail_rate_T2']*100:.1f}% under T+2** to **{h['fail_rate_T1']*100:.1f}% under T+1** "
        f"if processes stay as they are.",
        f"- Illustrative cost of fails rises from **£{h['cost_T2_gbp']:,.0f}** to "
        f"**£{h['cost_T1_gbp']:,.0f}** for the period; trades worth "
        f"**£{h['value_failing_T1_gbp']/1e6:,.1f}m** would miss settlement.",
        f"- Only **{h['affirmed_by_target']*100:.0f}%** of trades are affirmed by the "
        f"23:00 T+1 target today.",
        f"- Applying all {len(top)} fixes together cuts the T+1 fail rate to "
        f"**{allrow.fail_rate_T1*100:.1f}%**.",
        "",
        "## 2. Where the new fails come from",
        "",
        "| Last step to finish (critical path) | Fails T+2 | Fails T+1 | Share of T+1 fails |",
        "|---|---:|---:|---:|",
    ]
    for r in cp.itertuples():
        lines.append(f"| {r.critical_path} | {r.fails_T2} | {r.fails_T1} | {r.share_of_T1_fails_pct}% |")
    lines += [
        "",
        "Under T+2 most fails come from breaks that take more than a day to fix. "
        "Under T+1 the overnight buffer disappears, so timing problems - late FX, "
        "manual affirmation and client allocations from other time zones - become "
        "the largest sources of fails.",
        "",
        "## 3. Counterparty readiness",
        "",
        f"- **RED** (T+1 fail rate 15%+): {', '.join(red) if red else 'none'}",
        f"- **AMBER** (12-15%): {', '.join(amber) if amber else 'none'}",
        "",
        "Full scorecard: `outputs/v_counterparty_scorecard.csv`.",
        "",
        "## 4. Recommended roadmap (ranked by fails avoided)",
        "",
        "| # | Fix | T+1 fails avoided | Cost avoided |",
        "|---|---|---:|---:|",
    ]
    for i, r in enumerate(top.itertuples(), 1):
        lines.append(f"| {i} | {r.lever} | {r.fails_avoided} | £{r.cost_avoided_gbp:,.0f} |")
    lines += [
        f"| | **All combined** | **{allrow.fails_avoided}** | **£{allrow.cost_avoided_gbp:,.0f}** |",
        "",
        "## 5. Next steps",
        "",
        "1. Replace synthetic data with 3 months of real trade lifecycle timestamps.",
        "2. Agree milestone targets (allocation, affirmation) with front office and clients.",
        "3. Start counterparty outreach with RED counterparties first.",
        "4. Track the finality curve weekly until it meets the T+1 deadline target.",
    ]
    os.makedirs(os.path.join(HERE, "reports"), exist_ok=True)
    open(os.path.join(HERE, "reports", "readiness_memo.md"), "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
