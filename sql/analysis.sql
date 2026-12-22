-- name: 01_overall_metrics
-- Business question: How large is the customer base, and what share defaulted next month?
-- This is descriptive, not a forecast.
SELECT COUNT(*) AS customers,
       SUM(default_payment_next_month) AS defaults,
       ROUND(100.0 * SUM(default_payment_next_month) / COUNT(*), 2) AS default_rate_pct
FROM credit_clients;

-- name: 02_default_counts
-- Business question: How many customers defaulted versus did not default?
SELECT CASE WHEN default_payment_next_month = 1 THEN 'defaulted' ELSE 'not_defaulted' END AS outcome,
       COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM credit_clients), 2) AS customer_share_pct
FROM credit_clients
GROUP BY default_payment_next_month
ORDER BY default_payment_next_month DESC;

-- name: 03_average_credit_limit
-- Business question: How does the average credit limit compare across outcomes?
SELECT CASE WHEN default_payment_next_month = 1 THEN 'defaulted' ELSE 'not_defaulted' END AS outcome,
       COUNT(*) AS customers,
       ROUND(AVG(credit_limit_ntd), 2) AS avg_credit_limit_ntd
FROM credit_clients
GROUP BY default_payment_next_month
ORDER BY default_payment_next_month DESC;

-- name: 04_default_by_age_group
-- Business question: Which age groups have higher observed default rates?
-- Age associations should not be interpreted as causal effects.
SELECT age_group, COUNT(*) AS customers,
       SUM(default_payment_next_month) AS defaults,
       ROUND(100.0 * AVG(default_payment_next_month), 2) AS default_rate_pct
FROM credit_clients
GROUP BY age_group
ORDER BY default_rate_pct DESC, age_group;

-- name: 05_default_by_credit_band
-- Business question: How does observed default vary by granted credit limit band?
SELECT credit_limit_band, COUNT(*) AS customers,
       SUM(default_payment_next_month) AS defaults,
       ROUND(100.0 * AVG(default_payment_next_month), 2) AS default_rate_pct
FROM credit_clients
GROUP BY credit_limit_band
ORDER BY default_rate_pct DESC, credit_limit_band;

-- name: 06_default_by_education
-- Business question: What are the observed rates for each source education code?
-- Codes 0, 5, and 6 are retained as recorded; their meaning is not assumed.
SELECT education_code, COUNT(*) AS customers,
       SUM(default_payment_next_month) AS defaults,
       ROUND(100.0 * AVG(default_payment_next_month), 2) AS default_rate_pct
FROM credit_clients
GROUP BY education_code
ORDER BY education_code;

-- name: 07_default_by_marital_status
-- Business question: What are the observed rates for each source marital status code?
-- Code 0 is retained as recorded; demographic patterns are associations only.
SELECT marital_status_code, COUNT(*) AS customers,
       SUM(default_payment_next_month) AS defaults,
       ROUND(100.0 * AVG(default_payment_next_month), 2) AS default_rate_pct
FROM credit_clients
GROUP BY marital_status_code
ORDER BY marital_status_code;

-- name: 08_default_by_overdue_indicator
-- Business question: How do default rates differ when any of the prior six statuses is overdue?
SELECT CASE WHEN any_overdue_payment = 1 THEN 'any_overdue' ELSE 'none_overdue' END AS overdue_group,
       COUNT(*) AS customers, SUM(default_payment_next_month) AS defaults,
       ROUND(100.0 * AVG(default_payment_next_month), 2) AS default_rate_pct
FROM credit_clients
GROUP BY any_overdue_payment
ORDER BY any_overdue_payment DESC;

-- name: 09_september_status_and_default
-- Business question: How does the latest recorded repayment status relate to default?
-- Status codes -2 and 0 are retained without assigning undocumented meanings.
SELECT payment_status_sep, COUNT(*) AS customers,
       SUM(default_payment_next_month) AS defaults,
       ROUND(100.0 * AVG(default_payment_next_month), 2) AS default_rate_pct
FROM credit_clients
GROUP BY payment_status_sep
ORDER BY payment_status_sep;

-- name: 10_average_bill_and_payment
-- Business question: How do average six-month bill and payment amounts compare by outcome?
SELECT CASE WHEN default_payment_next_month = 1 THEN 'defaulted' ELSE 'not_defaulted' END AS outcome,
       COUNT(*) AS customers,
       ROUND(AVG((bill_amount_apr_ntd + bill_amount_may_ntd + bill_amount_jun_ntd +
                  bill_amount_jul_ntd + bill_amount_aug_ntd + bill_amount_sep_ntd) / 6.0), 2)
           AS avg_monthly_bill_ntd,
       ROUND(AVG((payment_amount_apr_ntd + payment_amount_may_ntd + payment_amount_jun_ntd +
                  payment_amount_jul_ntd + payment_amount_aug_ntd + payment_amount_sep_ntd) / 6.0), 2)
           AS avg_monthly_payment_ntd
FROM credit_clients
GROUP BY default_payment_next_month
ORDER BY default_payment_next_month DESC;

-- name: 11_highest_risk_segments
-- Business question: Which age and credit-limit segments exceed the overall default rate?
-- CROSS JOIN attaches one overall benchmark row; it is not a customer relationship.
-- Require 100 customers to avoid ranking very small cells.
WITH overall AS (
    SELECT AVG(default_payment_next_month) AS overall_rate FROM credit_clients
), segments AS (
    SELECT age_group, credit_limit_band, COUNT(*) AS customers,
           SUM(default_payment_next_month) AS defaults,
           AVG(default_payment_next_month) AS segment_rate
    FROM credit_clients
    GROUP BY age_group, credit_limit_band
    HAVING COUNT(*) >= 100
)
SELECT s.age_group, s.credit_limit_band, s.customers, s.defaults,
       ROUND(100.0 * s.segment_rate, 2) AS default_rate_pct,
       ROUND(100.0 * (s.segment_rate - o.overall_rate), 2) AS percentage_points_above_overall
FROM segments AS s CROSS JOIN overall AS o
WHERE s.segment_rate > o.overall_rate
ORDER BY s.segment_rate DESC, s.customers DESC
LIMIT 10;

-- name: 12_credit_limit_distribution
-- Business question: How are customers distributed across credit limit bands?
-- Window SUM supplies the cumulative share across ordered bands.
WITH distribution AS (
    SELECT credit_limit_band,
           CASE credit_limit_band
               WHEN 'under_50k' THEN 1 WHEN '50k_99k' THEN 2
               WHEN '100k_199k' THEN 3 WHEN '200k_499k' THEN 4 ELSE 5
           END AS band_order,
           COUNT(*) AS customers, ROUND(AVG(credit_limit_ntd), 2) AS avg_limit_ntd
    FROM credit_clients
    GROUP BY credit_limit_band
)
SELECT credit_limit_band, customers, avg_limit_ntd,
       ROUND(100.0 * customers / SUM(customers) OVER (), 2) AS share_pct,
       ROUND(100.0 * SUM(customers) OVER (ORDER BY band_order) /
             SUM(customers) OVER (), 2) AS cumulative_share_pct
FROM distribution
ORDER BY band_order;

-- name: 13_six_month_repayment_trends
-- Business question: How did mean bills, payments, and overdue share change from April to September 2005?
-- Monthly records are unpivoted from six columns of the same customer table.
WITH monthly AS (
    SELECT 1 AS month_order, 'Apr' AS month_2005, bill_amount_apr_ntd AS bill_ntd,
           payment_amount_apr_ntd AS payment_ntd, CASE WHEN payment_status_apr > 0 THEN 1 ELSE 0 END AS overdue
    FROM credit_clients
    UNION ALL
    SELECT 2, 'May', bill_amount_may_ntd, payment_amount_may_ntd,
           CASE WHEN payment_status_may > 0 THEN 1 ELSE 0 END FROM credit_clients
    UNION ALL
    SELECT 3, 'Jun', bill_amount_jun_ntd, payment_amount_jun_ntd,
           CASE WHEN payment_status_jun > 0 THEN 1 ELSE 0 END FROM credit_clients
    UNION ALL
    SELECT 4, 'Jul', bill_amount_jul_ntd, payment_amount_jul_ntd,
           CASE WHEN payment_status_jul > 0 THEN 1 ELSE 0 END FROM credit_clients
    UNION ALL
    SELECT 5, 'Aug', bill_amount_aug_ntd, payment_amount_aug_ntd,
           CASE WHEN payment_status_aug > 0 THEN 1 ELSE 0 END FROM credit_clients
    UNION ALL
    SELECT 6, 'Sep', bill_amount_sep_ntd, payment_amount_sep_ntd,
           CASE WHEN payment_status_sep > 0 THEN 1 ELSE 0 END FROM credit_clients
)
SELECT month_order, month_2005, COUNT(*) AS customer_months,
       ROUND(AVG(bill_ntd), 2) AS avg_bill_ntd,
       ROUND(AVG(payment_ntd), 2) AS avg_payment_ntd,
       ROUND(100.0 * AVG(overdue), 2) AS overdue_share_pct
FROM monthly
GROUP BY month_order, month_2005
ORDER BY month_order;

-- name: 14_segment_ranking
-- Business question: Within each age group, how do credit bands rank by default rate?
-- Filter cells below 100 customers before assigning ranks.
WITH segments AS (
    SELECT age_group, credit_limit_band, COUNT(*) AS customers,
           SUM(default_payment_next_month) AS defaults,
           AVG(default_payment_next_month) AS default_rate
    FROM credit_clients
    GROUP BY age_group, credit_limit_band
    HAVING COUNT(*) >= 100
)
SELECT age_group, credit_limit_band, customers, defaults,
       ROUND(100.0 * default_rate, 2) AS default_rate_pct,
       DENSE_RANK() OVER (PARTITION BY age_group ORDER BY default_rate DESC) AS risk_rank_within_age
FROM segments
ORDER BY age_group, risk_rank_within_age, credit_limit_band;

-- name: 15_combined_risk_segmentation
-- Business question: How do overdue history and credit band combine into broad risk groups?
-- These are descriptive groups, not lending decisions or predictions.
WITH labeled AS (
    SELECT customer_id, default_payment_next_month,
           CASE WHEN any_overdue_payment = 1 THEN 'any_overdue' ELSE 'none_overdue' END AS overdue_group,
           CASE WHEN credit_limit_ntd < 100000 THEN 'under_100k'
                WHEN credit_limit_ntd < 500000 THEN '100k_to_499k'
                ELSE '500k_plus' END AS limit_group
    FROM credit_clients
), segments AS (
    SELECT overdue_group, limit_group, COUNT(*) AS customers,
           SUM(default_payment_next_month) AS defaults,
           AVG(default_payment_next_month) AS default_rate
    FROM labeled
    GROUP BY overdue_group, limit_group
    HAVING COUNT(*) >= 100
)
SELECT overdue_group, limit_group, customers, defaults,
       ROUND(100.0 * default_rate, 2) AS default_rate_pct
FROM segments
ORDER BY default_rate DESC, customers DESC;

-- name: 16_overdue_month_count
-- Business question: Is default rate higher for customers with more overdue months?
-- This is an association; counts are based on positive payment status codes.
WITH customer_overdue AS (
    SELECT customer_id, default_payment_next_month,
           (CASE WHEN payment_status_apr > 0 THEN 1 ELSE 0 END +
            CASE WHEN payment_status_may > 0 THEN 1 ELSE 0 END +
            CASE WHEN payment_status_jun > 0 THEN 1 ELSE 0 END +
            CASE WHEN payment_status_jul > 0 THEN 1 ELSE 0 END +
            CASE WHEN payment_status_aug > 0 THEN 1 ELSE 0 END +
            CASE WHEN payment_status_sep > 0 THEN 1 ELSE 0 END) AS overdue_months
    FROM credit_clients
)
SELECT overdue_months, COUNT(*) AS customers,
       SUM(default_payment_next_month) AS defaults,
       ROUND(100.0 * AVG(default_payment_next_month), 2) AS default_rate_pct
FROM customer_overdue
GROUP BY overdue_months
HAVING COUNT(*) >= 100
ORDER BY overdue_months;
