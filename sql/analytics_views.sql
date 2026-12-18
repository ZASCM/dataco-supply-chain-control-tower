-- DataCo Supply Chain Control Tower | SQLite analytical views
-- Extracted from the project's SQLite schema (no record values included).
-- Prerequisite: the existing typed, cleaned clean_orders table.
-- Run on a clean database containing that table, without these views.
-- Original raw-to-clean transformation is not reconstructed here.
-- Cost rates are illustrative currency units per shipment-eligible order.

CREATE VIEW dim_customer_segment AS
SELECT DISTINCT
    customer_segment
FROM clean_orders;

CREATE VIEW dim_date AS

WITH RECURSIVE calendar(d) AS (

    SELECT MIN(order_date_iso)
    FROM clean_orders

    UNION ALL

    SELECT date(d, '+1 day')
    FROM calendar

    WHERE d < (
        SELECT MAX(shipping_date_iso)
        FROM clean_orders
    )
)

SELECT
    d AS date_key,

    CAST(
        strftime('%Y', d) AS INTEGER
    ) AS year,

    CAST(
        strftime('%m', d) AS INTEGER
    ) AS month_number,

    strftime('%Y-%m', d) AS year_month,

    'Q' || (
        1 + (
            CAST(strftime('%m', d) AS INTEGER) - 1
        ) / 3
    ) AS quarter

FROM calendar;

CREATE VIEW dim_geography AS
SELECT DISTINCT
    market || '|' ||
    order_region || '|' ||
    order_country AS geography_key,

    market,
    order_region,
    order_country

FROM clean_orders;

CREATE VIEW dim_product AS
SELECT DISTINCT
    product_id,
    product_name,
    category_id,
    category_name,
    department_id,
    department_name,
    category_name || ' [' ||
        category_id || ']' AS category_label
FROM clean_orders;

CREATE VIEW dim_shipping_mode AS
SELECT DISTINCT
    shipping_mode
FROM clean_orders;

CREATE VIEW fact_order_lines AS
SELECT
    source_row,
    order_item_id,
    order_id,
    product_id,

    order_date_iso AS order_date_key,
    shipping_date_iso AS shipping_date_key,

    shipping_mode,

    market || '|' ||
    order_region || '|' ||
    order_country AS geography_key,

    customer_segment,
    quantity,
    actual_days,
    scheduled_days,
    shipping_variance_days,
    late_flag,
    source_late_flag,
    order_status,
    delivery_status,
    sales,
    net_item_total,
    discount_rate,
    reported_profit

FROM clean_orders;

CREATE VIEW v_order_shipping AS
SELECT
    order_id,
    MIN(order_date_iso) AS order_date,
    MIN(shipping_mode) AS shipping_mode,
    MIN(market) AS market,
    COUNT(*) AS order_lines,
    COUNT(late_flag) AS eligible_lines,
    MAX(late_flag) AS order_late_flag,
    SUM(quantity) AS ordered_units,

    SUM(CASE
        WHEN late_flag IS NOT NULL
        THEN net_item_total
    END) AS eligible_net_sales

FROM clean_orders
GROUP BY order_id;

CREATE VIEW v_cost_scenario AS

WITH rates(shipping_mode, assumed_cost) AS (
    VALUES
        ('Standard Class', 5.0),
        ('Second Class', 8.0),
        ('First Class', 12.0),
        ('Same Day', 18.0)
)

SELECT
    o.*,
    r.assumed_cost AS estimated_shipping_cost
FROM v_order_shipping AS o

LEFT JOIN rates AS r
    ON o.shipping_mode = r.shipping_mode

WHERE o.eligible_lines > 0;

CREATE VIEW fact_orders AS

WITH order_attributes AS (
    SELECT
        order_id,

        MIN(
            market || '|' ||
            order_region || '|' ||
            order_country
        ) AS geography_key,

        MIN(customer_segment) AS customer_segment

    FROM clean_orders
    GROUP BY order_id
)

SELECT
    o.order_id,
    o.order_date AS order_date_key,
    o.shipping_mode,

    a.geography_key,
    a.customer_segment,

    o.order_lines,
    o.eligible_lines,
    o.order_late_flag,
    o.ordered_units,
    o.eligible_net_sales,

    s.estimated_shipping_cost

FROM v_order_shipping AS o

INNER JOIN order_attributes AS a
    ON o.order_id = a.order_id

LEFT JOIN v_cost_scenario AS s
    ON o.order_id = s.order_id;
