-- Top 3 products by revenue inside each category
-- Techniques: CTE, ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)
WITH product_rev AS (
    SELECT category, product, SUM(quantity) AS units, SUM(revenue) AS revenue
    FROM sales
    GROUP BY category, product
),
numbered AS (
    SELECT
        category, product, units, revenue,
        ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC) AS rn
    FROM product_rev
)
SELECT category, rn AS rank_in_category, product, units, ROUND(revenue, 2) AS revenue
FROM numbered
WHERE rn <= 3
ORDER BY category, rn;
