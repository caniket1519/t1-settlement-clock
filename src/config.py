"""
Settlement Clock - configuration.

Every number here is an ASSUMPTION for a synthetic simulation, not market data.
Change a value, re-run `python run.py`, and every output (tables, charts,
memo) is rebuilt. That is the point of the project: test "what if" questions
about the UK move from T+2 to T+1 settlement (11 October 2027).
"""

SEED = 1519
N_BUSINESS_DAYS = 60          # length of the simulated trading period
TRADES_PER_DAY = (180, 260)   # min / max trades booked per day
START_DATE = "2026-09-01"     # synthetic period, clearly not real trading data

# ---------------------------------------------------------------------------
# Time model: all clock times are UK time, measured in HOURS from 00:00 on
# trade date (T). So 19.0 = 19:00 on T, 36.0 = 12:00 on T+1.
# ---------------------------------------------------------------------------
SETTLEMENT_READY_BY = 12.0    # prerequisites must be complete by 12:00 on S
CYCLES = {"T+2": 2, "T+1": 1}

# Industry-style internal targets used for the T+1 "milestone" view.
# These are assumptions for the model, check the Accelerated Settlement
# Taskforce report for the real recommended timings.
TARGETS_T1 = {
    "allocation": 19.0,       # allocations sent by 19:00 on T
    "affirmation": 23.0,      # confirmation / affirmation by 23:00 on T
}

# ---------------------------------------------------------------------------
# Who we trade with
# ---------------------------------------------------------------------------
CLIENT_REGIONS = {
    # share of trades, typical working-hours offset vs UK (hours)
    "UK":     {"share": 0.44, "tz_offset": 0,  "base_ccy": "GBP"},
    "Europe": {"share": 0.20, "tz_offset": 1,  "base_ccy": "EUR"},
    "US":     {"share": 0.21, "tz_offset": -5, "base_ccy": "USD"},
    "APAC":   {"share": 0.15, "tz_offset": 8,  "base_ccy": "SGD"},
}

# Fictional counterparties with different levels of post-trade automation.
# auto_affirm = share of trades affirmed automatically through central matching
# ssi_quality = probability the standing settlement instructions are correct
COUNTERPARTIES = [
    # name,                 auto_affirm, ssi_quality, weight
    ("Northbridge Securities",   0.95, 0.998, 14),
    ("Kestrel Capital Markets",  0.90, 0.996, 12),
    ("Harbourline Brokers",      0.80, 0.994, 11),
    ("Aldwych Prime",            0.85, 0.993, 10),
    ("Meridian Custody",         0.70, 0.990, 9),
    ("Thistle Asset Services",   0.55, 0.988, 8),
    ("Gannet Global Markets",    0.60, 0.985, 8),
    ("Lagan Street Partners",    0.40, 0.986, 7),
    ("Orient Pearl Securities",  0.35, 0.980, 7),
    ("Hudson Quay Trading",      0.65, 0.990, 6),
    ("Fenland Investment Mgmt",  0.25, 0.982, 4),
    ("Sapphire Bay Funds",       0.20, 0.975, 4),
]

# ---------------------------------------------------------------------------
# Lags (hours) - drawn from lognormal-ish distributions in the generator
# ---------------------------------------------------------------------------
ALLOC_LAG_MEDIAN = 1.5        # execution -> allocation
CONFIRM_LAG_MEDIAN = 0.6      # allocation -> confirmation
MANUAL_AFFIRM_NEXT_DAY = True # manual affirmers work in their own office hours

# Trade breaks (mismatches found when matching) - share of trades and
# typical hours to resolve once found. Same 8 break types as my
# trade-reconciliation-sql project, so the two projects connect.
BREAKS = {
    # type:                 (probability, median_hours_to_fix)
    "price_mismatch":        (0.022, 3.0),
    "quantity_mismatch":     (0.015, 4.0),
    "ssi_mismatch":          (0.000, 18.0),   # driven by counterparty ssi_quality
    "missing_trade":         (0.006, 20.0),
    "duplicate_booking":     (0.004, 6.0),
    "settle_date_mismatch":  (0.010, 8.0),
    "counterparty_mismatch": (0.005, 10.0),
    "commission_mismatch":   (0.018, 5.0),
}

# Securities availability: share of SELL trades where stock is not in
# position on T (on loan, in transit) and must be recalled or borrowed.
SHORT_INVENTORY_PROB = 0.035
RECALL_HOURS = (20, 52)       # min / max hours to get stock back

# FX funding for non-GBP clients: if the FX is booked late on T, the
# currency may not arrive in time. Many overseas clients already hold GBP,
# so only a share of their purchases need an FX trade.
FX_NEEDED_SHARE = 0.35
FX_BOOK_LAG_MEDIAN = 1.5      # execution -> FX booked
FX_CUTOFF_SAME_DAY = 16.0     # FX booked after 16:00 on T funds a day later

# ---------------------------------------------------------------------------
# Cost of a fail (illustrative): funding cost + penalty-style charge,
# expressed in basis points of trade value per day late.
# ---------------------------------------------------------------------------
FAIL_COST_BPS_PER_DAY = 1.5
FIXED_COST_PER_FAIL_GBP = 45  # ops time to chase, re-instruct and report

# ---------------------------------------------------------------------------
# Improvement levers tested in levers.py
# ---------------------------------------------------------------------------
LEVER_AUTO_AFFIRM_TARGET = 0.90   # lift low-automation counterparties to 90%
LEVER_ALLOC_LAG_MEDIAN = 0.5      # allocations sent within ~30 minutes
LEVER_RECALL_EARLY_HOURS = 14     # recall at execution, not next morning
