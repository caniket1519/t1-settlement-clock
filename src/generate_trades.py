"""
Generate a synthetic book of UK equity trades with the raw ingredients of
the post-trade lifecycle (lags, breaks, inventory and FX needs).

The generator stores PRIMITIVES (how long each step takes, which break
happened) rather than final timestamps. The lifecycle clock in clock.py turns
primitives into timestamps. This separation is what lets levers.py ask
"what if this step were faster?" and recompute everything consistently.
"""
import numpy as np
import pandas as pd

import config as C


def _client_wait(exec_h, tz_offset, open_h=8.0, close_h=18.0):
    """Hours until the client's office is open (allocation needs a human
    on the client side unless it is automated)."""
    local = (exec_h + tz_offset) % 24
    if open_h <= local < close_h:
        return 0.0
    return (open_h - local) % 24


def generate(seed=C.SEED):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(C.START_DATE, periods=C.N_BUSINESS_DAYS)

    regions = list(C.CLIENT_REGIONS)
    region_p = np.array([C.CLIENT_REGIONS[r]["share"] for r in regions])
    region_p = region_p / region_p.sum()

    cp_names = [c[0] for c in C.COUNTERPARTIES]
    cp_w = np.array([c[3] for c in C.COUNTERPARTIES], float)
    cp_w /= cp_w.sum()
    cp_auto = {c[0]: c[1] for c in C.COUNTERPARTIES}
    cp_ssi = {c[0]: c[2] for c in C.COUNTERPARTIES}

    break_types = [b for b in C.BREAKS if b != "ssi_mismatch"]
    break_p = np.array([C.BREAKS[b][0] for b in break_types])

    rows = []
    tid = 0
    for d in days:
        n = rng.integers(*C.TRADES_PER_DAY)
        # U-shaped intraday volume: busy at the open and into the close
        mix = rng.random(n)
        exec_h = np.where(
            mix < 0.30, rng.uniform(8.0, 10.0, n),
            np.where(mix < 0.70, rng.uniform(10.0, 15.0, n),
                     rng.uniform(15.0, 16.5, n)))
        for i in range(n):
            tid += 1
            region = rng.choice(regions, p=region_p)
            cp = rng.choice(cp_names, p=cp_w)
            side = "BUY" if rng.random() < 0.52 else "SELL"
            qty = int(rng.lognormal(8.2, 1.0)) // 10 * 10 + 10
            price = round(float(rng.lognormal(1.6, 0.8)), 3)
            value = round(qty * price, 2)
            eh = float(exec_h[i])

            # break: SSI breaks depend on counterparty data quality,
            # other breaks follow the base rates in config
            brk, fix = "none", 0.0
            if rng.random() > cp_ssi[cp]:
                brk = "ssi_mismatch"
            elif rng.random() < break_p.sum():
                brk = rng.choice(break_types, p=break_p / break_p.sum())
            if brk != "none":
                fix = float(rng.lognormal(np.log(C.BREAKS[brk][1]), 0.6))

            base_ccy = C.CLIENT_REGIONS[region]["base_ccy"]
            short = side == "SELL" and rng.random() < C.SHORT_INVENTORY_PROB
            fx = (side == "BUY" and base_ccy != "GBP"
                  and rng.random() < C.FX_NEEDED_SHARE)
            rows.append({
                "trade_id": f"TRD{tid:06d}",
                "trade_date": d.date(),
                "exec_hour": round(eh, 3),
                "client_region": region,
                "counterparty": cp,
                "side": side,
                "isin": f"GB00SYN{rng.integers(0, 400):05d}",
                "quantity": qty,
                "price_gbp": price,
                "value_gbp": value,
                # --- primitives used by the lifecycle clock ---
                "client_wait_h": round(_client_wait(
                    eh, C.CLIENT_REGIONS[region]["tz_offset"]), 3),
                "alloc_lag_h": round(float(rng.lognormal(
                    np.log(C.ALLOC_LAG_MEDIAN), 0.9)), 3),
                "confirm_lag_h": round(float(rng.lognormal(
                    np.log(C.CONFIRM_LAG_MEDIAN), 0.5)), 3),
                "auto_draw": round(float(rng.random()), 4),
                "cp_auto_rate": cp_auto[cp],
                "manual_affirm_h": round(float(rng.lognormal(np.log(2.0), 0.8)), 3),
                "break_type": brk,
                "break_fix_h": round(fix, 3),
                "short_inventory": bool(short),
                "recall_h": round(float(rng.uniform(*C.RECALL_HOURS)), 3) if short else 0.0,
                "needs_fx": bool(fx),
                "fx_ccy": base_ccy if fx else "",
                "fx_book_lag_h": round(float(rng.lognormal(
                    np.log(C.FX_BOOK_LAG_MEDIAN), 0.9)), 3),
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = generate()
    print(df.shape)
    print(df.head())
