-- Regional sales report (monthly)
-- Shows: revenue per region per month, rank within the month, share of month, month-over-month growth.
-- Techniques: chained CTEs, RANK(), SUM() OVER (PARTITION BY), LAG() OVER (PARTITION BY)
WITH monthly AS (
    SELECT
        order_month,
        region,
        COUNT(*)     AS orders,
        SUM(revenue) AS revenue
    FROM sales
    GROUP BY order_month, region
),
ranked AS (
    SELECT
        order_month,
        region,
        orders,
        revenue,
        RANK() OVER (PARTITION BY order_month ORDER BY revenue DESC)       AS rank_in_month,
        revenue * 100.0 / SUM(revenue) OVER (PARTITION BY order_month)     AS pct_of_month,
        LAG(revenue) OVER (PARTITION BY region ORDER BY order_month)       AS prev_month_revenue
    FROM monthly
)
SELECT
    order_month,
    region,
    orders,
    ROUND(revenue, 2)       AS revenue,
    rank_in_month,
    ROUND(pct_of_month, 2)  AS pct_of_month,
    ROUND((revenue - prev_month_revenue) * 100.0 / prev_month_revenue, 2) AS mom_growth_pct
FROM ranked
ORDER BY order_month, rank_in_month;
