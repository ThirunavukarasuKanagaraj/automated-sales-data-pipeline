-- Daily revenue report
-- Shows: orders, revenue, 7-day moving average, day-over-day change, month-to-date running total.
-- Techniques: CTE, AVG() OVER (ROWS BETWEEN), LAG(), SUM() OVER (PARTITION BY ... ORDER BY ...)
WITH daily AS (
    SELECT
        order_date,
        order_month,
        COUNT(*)     AS orders,
        SUM(revenue) AS revenue
    FROM sales
    GROUP BY order_date, order_month
)
SELECT
    order_date,
    orders,
    ROUND(revenue, 2)                                                                  AS revenue,
    ROUND(AVG(revenue) OVER (ORDER BY order_date
                             ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2)             AS revenue_7d_avg,
    ROUND(revenue - LAG(revenue) OVER (ORDER BY order_date), 2)                        AS dod_change,
    ROUND(SUM(revenue) OVER (PARTITION BY order_month ORDER BY order_date), 2)         AS month_to_date_revenue
FROM daily
ORDER BY order_date;
