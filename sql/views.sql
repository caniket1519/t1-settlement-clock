-- Settlement Clock - analysis views (SQLite)
-- Table `trades` is written by run.py: one row per trade with lifecycle
-- timestamps (hours from 00:00 on trade date), slack, fail flags and cost.

-- 1. Headline: how does the fail rate move from T+2 to T+1?
DROP VIEW IF EXISTS v_headline;
CREATE VIEW v_headline AS
SELECT COUNT(*)                                   AS trades,
       ROUND(100.0 * AVG(fail_T2), 2)             AS fail_pct_T2,
       ROUND(100.0 * AVG(fail_T1), 2)             AS fail_pct_T1,
       SUM(fail_T2)                               AS fails_T2,
       SUM(fail_T1)                               AS fails_T1,
       ROUND(SUM(cost_T2_gbp), 0)                 AS cost_T2_gbp,
       ROUND(SUM(cost_T1_gbp), 0)                 AS cost_T1_gbp,
       ROUND(100.0 * AVG(affirm_by_target), 1)    AS affirmed_by_2300_pct
FROM trades;

-- 2. Critical path: what is the LAST step holding each failing trade back?
DROP VIEW IF EXISTS v_critical_path;
CREATE VIEW v_critical_path AS
SELECT critical_path,
       SUM(fail_T2)                                         AS fails_T2,
       SUM(fail_T1)                                         AS fails_T1,
       SUM(fail_T1) - SUM(fail_T2)                          AS new_fails_from_T1,
       ROUND(100.0 * SUM(fail_T1) / (SELECT SUM(fail_T1) FROM trades), 1)
                                                            AS share_of_T1_fails_pct,
       ROUND(SUM(cost_T1_gbp), 0)                           AS cost_T1_gbp
FROM trades
GROUP BY critical_path
HAVING SUM(fail_T1) > 0
ORDER BY fails_T1 DESC;

-- 3. Counterparty readiness scorecard with a RAG rating.
--    Uses a window function to rank counterparties by T+1 fail rate.
DROP VIEW IF EXISTS v_counterparty_scorecard;
CREATE VIEW v_counterparty_scorecard AS
WITH ordered AS (           -- median slack per counterparty (SQLite has no MEDIAN)
    SELECT counterparty, slack_T1_h,
           ROW_NUMBER() OVER (PARTITION BY counterparty ORDER BY slack_T1_h) AS rn,
           COUNT(*)     OVER (PARTITION BY counterparty)                     AS n
    FROM trades
),
med AS (
    SELECT counterparty, AVG(slack_T1_h) AS median_slack_T1_h
    FROM ordered
    WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY counterparty
),
cp AS (
    SELECT t.counterparty,
           COUNT(*)                                    AS trades,
           ROUND(100.0 * AVG(t.auto_affirmed), 1)      AS auto_affirm_pct,
           ROUND(100.0 * AVG(t.affirm_by_target), 1)   AS affirmed_by_2300_pct,
           ROUND(100.0 * AVG(t.fail_T2), 2)            AS fail_pct_T2,
           ROUND(100.0 * AVG(t.fail_T1), 2)            AS fail_pct_T1,
           ROUND(m.median_slack_T1_h, 1)               AS median_slack_T1_h,
           ROUND(SUM(t.cost_T1_gbp), 0)                AS cost_T1_gbp
    FROM trades t JOIN med m USING (counterparty)
    GROUP BY t.counterparty
)
SELECT *,
       RANK() OVER (ORDER BY fail_pct_T1 DESC)         AS risk_rank,
       CASE WHEN fail_pct_T1 >= 15 THEN 'RED'
            WHEN fail_pct_T1 >= 12 THEN 'AMBER'
            ELSE 'GREEN' END                           AS readiness_rag
FROM cp
ORDER BY risk_rank;

-- 4. When do failing trades happen? Region x execution hour heat map.
DROP VIEW IF EXISTS v_region_hour;
CREATE VIEW v_region_hour AS
SELECT client_region,
       CAST(exec_hour AS INTEGER)                      AS exec_hour,
       COUNT(*)                                        AS trades,
       ROUND(100.0 * AVG(fail_T1), 1)                  AS fail_pct_T1
FROM trades
GROUP BY client_region, CAST(exec_hour AS INTEGER);

-- 5. Break ageing: how long breaks take to clear, by type, and how many
--    still clear in time under each cycle.
DROP VIEW IF EXISTS v_break_ageing;
CREATE VIEW v_break_ageing AS
SELECT break_type,
       COUNT(*)                                             AS breaks,
       ROUND(AVG(break_clear_t - affirm_t), 1)              AS avg_hours_to_clear,
       SUM(CASE WHEN break_clear_t - affirm_t <= 12 THEN 1 ELSE 0 END) AS cleared_within_12h,
       SUM(CASE WHEN break_clear_t - affirm_t > 24 THEN 1 ELSE 0 END)  AS older_than_24h,
       ROUND(100.0 * AVG(fail_T1), 1)                       AS fail_pct_T1
FROM trades
WHERE break_type <> 'none'
GROUP BY break_type
ORDER BY fail_pct_T1 DESC;

-- 6. Daily trend with a 5-day moving average of the T+1 fail rate.
DROP VIEW IF EXISTS v_daily_trend;
CREATE VIEW v_daily_trend AS
WITH d AS (
    SELECT trade_date,
           COUNT(*)                          AS trades,
           ROUND(100.0 * AVG(fail_T1), 2)    AS fail_pct_T1,
           ROUND(100.0 * AVG(fail_T2), 2)    AS fail_pct_T2
    FROM trades GROUP BY trade_date
)
SELECT *,
       ROUND(AVG(fail_pct_T1) OVER (ORDER BY trade_date
             ROWS BETWEEN 4 PRECEDING AND CURRENT ROW), 2) AS fail_pct_T1_ma5
FROM d ORDER BY trade_date;
