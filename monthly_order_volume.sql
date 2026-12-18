-- DataCo Page 4: booked order volume, before shipment outcome.
-- One row per calendar month; all historical unique orders, including canceled.
-- Not fulfilled quantities, unconstrained demand, or SKU demand.
SELECT
    date(order_date_key, 'start of month') AS month_start,
    COUNT(*) AS actual_orders,
    SUM(ordered_units) AS ordered_units,
    ROUND(1.0 * SUM(ordered_units) / COUNT(*), 4) AS units_per_order,
    COUNT(DISTINCT order_date_key) AS observed_days
FROM fact_orders
GROUP BY date(order_date_key, 'start of month')
ORDER BY month_start;
