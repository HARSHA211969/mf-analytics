-- Bluestock MF Analytics - 10 analytical queries on db/bluestock_mf.db
-- Run all:  python scripts/run_queries.py   (results -> sql/query_results.md)
-- Or:       sqlite3 db/bluestock_mf.db < sql/queries.sql

-- Q1. Top 5 funds by AUM
SELECT f.scheme_name, f.fund_house, p.aum_crore
FROM fact_performance p
JOIN dim_fund f USING (amfi_code)
ORDER BY p.aum_crore DESC
LIMIT 5;

-- Q2. Average NAV per month (all 40 schemes; last 12 months shown)
SELECT substr(nav_date, 1, 7) AS month,
       ROUND(AVG(nav), 2)     AS avg_nav,
       COUNT(DISTINCT amfi_code) AS schemes
FROM fact_nav
GROUP BY month
ORDER BY month DESC
LIMIT 12;

-- Q3. SIP inflow year-on-year growth (calendar year totals)
WITH yearly AS (
    SELECT substr(month, 1, 4) AS year, SUM(sip_inflow_crore) AS sip_inflow_crore
    FROM fact_sip_industry
    GROUP BY year
)
SELECT year,
       sip_inflow_crore,
       ROUND(100.0 * (sip_inflow_crore - LAG(sip_inflow_crore) OVER (ORDER BY year))
             / LAG(sip_inflow_crore) OVER (ORDER BY year), 2) AS yoy_growth_pct
FROM yearly
ORDER BY year;

-- Q4. Transactions by state
SELECT state,
       COUNT(*)                         AS transactions,
       COUNT(DISTINCT investor_id)      AS investors,
       ROUND(SUM(amount_inr) / 1e7, 2)  AS total_amount_crore
FROM fact_transactions
GROUP BY state
ORDER BY total_amount_crore DESC;

-- Q5. Funds with expense ratio below 1%
SELECT scheme_name, plan, sub_category, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1
ORDER BY expense_ratio_pct;

-- Q6. Fund house AUM growth: first vs latest quarter in the data
WITH bounds AS (SELECT MIN(date) AS first_q, MAX(date) AS last_q FROM fact_aum)
SELECT a.fund_house,
       a.aum_crore AS aum_first_q,
       b.aum_crore AS aum_latest_q,
       ROUND(100.0 * (b.aum_crore - a.aum_crore) / a.aum_crore, 1) AS growth_pct
FROM fact_aum a
JOIN fact_aum b ON a.fund_house = b.fund_house
JOIN bounds ON a.date = bounds.first_q AND b.date = bounds.last_q
ORDER BY aum_latest_q DESC;

-- Q7. Net inflows by category for FY25 (Apr 2024 - Mar 2025)
SELECT category, ROUND(SUM(net_inflow_crore), 0) AS net_inflow_crore_fy25
FROM fact_category_inflows
WHERE month BETWEEN '2024-04-01' AND '2025-03-31'
GROUP BY category
ORDER BY net_inflow_crore_fy25 DESC;

-- Q8. Best 3-year performer in each sub-category (window function)
SELECT sub_category, scheme_name, return_3yr_pct, sharpe_ratio
FROM (
    SELECT f.sub_category, f.scheme_name, p.return_3yr_pct, p.sharpe_ratio,
           RANK() OVER (PARTITION BY f.sub_category ORDER BY p.return_3yr_pct DESC) AS rnk
    FROM fact_performance p
    JOIN dim_fund f USING (amfi_code)
)
WHERE rnk = 1
ORDER BY return_3yr_pct DESC;

-- Q9. Average SIP amount by age group and city tier
SELECT age_group,
       ROUND(AVG(CASE WHEN city_tier = 'T30' THEN amount_inr END), 0) AS avg_sip_t30,
       ROUND(AVG(CASE WHEN city_tier = 'B30' THEN amount_inr END), 0) AS avg_sip_b30,
       COUNT(*) AS sip_count
FROM fact_transactions
WHERE transaction_type = 'SIP'
GROUP BY age_group
ORDER BY age_group;

-- Q10. Fund vs NIFTY 100: 1-year return comparison for large-cap funds
WITH last_d AS (SELECT MAX(nav_date) AS d FROM fact_nav),
start_d AS (SELECT MIN(nav_date) AS d FROM fact_nav WHERE nav_date >= date((SELECT d FROM last_d), '-1 year')),
fund_ret AS (
    SELECT n.amfi_code,
           100.0 * (MAX(CASE WHEN n.nav_date = (SELECT d FROM last_d) THEN n.nav END)
                  / MAX(CASE WHEN n.nav_date = (SELECT d FROM start_d) THEN n.nav END) - 1) AS ret_1y
    FROM fact_nav n GROUP BY n.amfi_code
),
bench_ret AS (
    SELECT 100.0 * (MAX(CASE WHEN date = (SELECT d FROM last_d) THEN close_value END)
                  / MAX(CASE WHEN date = (SELECT d FROM start_d) THEN close_value END) - 1) AS ret_1y
    FROM fact_benchmark WHERE index_name = 'NIFTY100'
)
SELECT f.scheme_name,
       ROUND(r.ret_1y, 2)                        AS fund_1y_pct,
       ROUND((SELECT ret_1y FROM bench_ret), 2)  AS nifty100_1y_pct,
       ROUND(r.ret_1y - (SELECT ret_1y FROM bench_ret), 2) AS excess_pct
FROM fund_ret r
JOIN dim_fund f USING (amfi_code)
WHERE f.sub_category = 'Large Cap'
ORDER BY excess_pct DESC;
