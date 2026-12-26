
-- =====================================================
-- ZIPPTO NIGHT OWL ANALYTICS
-- SQL BUSINESS ANALYSIS
-- Analysis period: 28 September 2026 onwards
-- Night: 00:00 to 03:59 IST
-- Table: clean_orders
-- =====================================================


-- Q1. Count delivered orders
-- Both all-period and since-launch counts

SELECT
    COUNT(*) AS all_period_delivered_orders,
    SUM(
        CASE
            WHEN LOWER(CAST(since_launch AS TEXT)) IN ('true', '1')
            THEN 1 ELSE 0
        END
    ) AS since_launch_delivered_orders
FROM clean_orders;


-- Q2. Calculate net GMV by city
-- Net GMV = GMV - Discount

SELECT
    city,
    COUNT(*) AS total_orders,
    SUM(gmv) AS gross_gmv,
    SUM(discount) AS total_discount,
    SUM(gmv - discount) AS net_gmv
FROM clean_orders
WHERE LOWER(CAST(since_launch AS TEXT)) IN ('true', '1')
GROUP BY city
ORDER BY net_gmv DESC;


-- Q3. Calculate night order share

SELECT
    COUNT(*) AS total_orders,
    SUM(
        CASE WHEN hour_band = 'Night'
        THEN 1 ELSE 0 END
    ) AS night_orders,
    ROUND(
        100.0 * SUM(
            CASE WHEN hour_band = 'Night'
            THEN 1 ELSE 0 END
        ) / COUNT(*), 2
    ) AS night_order_share_percentage
FROM clean_orders
WHERE LOWER(CAST(since_launch AS TEXT)) IN ('true', '1');


-- Q4. Compare night and day AOV
-- AOV = Average GMV per order

SELECT
    hour_band,
    COUNT(*) AS total_orders,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM clean_orders
WHERE LOWER(CAST(since_launch AS TEXT)) IN ('true', '1')
GROUP BY hour_band;


-- Q5. Calculate on-time delivery percentage
-- On time = delivered_minutes <= promised_minutes

SELECT
    hour_band,
    COUNT(*) AS total_orders,
    SUM(
        CASE
            WHEN delivered_minutes <= promised_minutes
            THEN 1 ELSE 0
        END
    ) AS on_time_orders,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN delivered_minutes <= promised_minutes
                THEN 1 ELSE 0
            END
        ) / COUNT(*), 2
    ) AS on_time_percentage
FROM clean_orders
WHERE LOWER(CAST(since_launch AS TEXT)) IN ('true', '1')
GROUP BY hour_band;


-- =====================================================
-- Q6. NIGHT VS DAY CONTRIBUTION MARGIN PER ORDER
-- Net revenue = 22% of (GMV - discount) + delivery fee
-- Variable cost = Rider cost + Packaging cost
-- Night fixed cost = 16 stores * 56 nights * Rs.2300
-- =====================================================

WITH order_economics AS (
    SELECT
        o.order_id,
        o.hour_band,
        o.gmv,
        o.discount,
        o.delivery_fee,
        r.rider_cost_per_order,

        (0.22 * (o.gmv - o.discount)
            + o.delivery_fee) AS net_revenue,

        (r.rider_cost_per_order + 7.0) AS variable_cost

    FROM clean_orders o
    JOIN rider_cost_by_hour r
        ON o.hour = r.hour

    WHERE LOWER(CAST(o.since_launch AS TEXT))
        IN ('true', '1')
),

band_summary AS (
    SELECT
        hour_band,
        COUNT(*) AS total_orders,
        SUM(net_revenue) AS net_revenue,
        SUM(net_revenue - variable_cost)
            AS variable_contribution

    FROM order_economics
    GROUP BY hour_band
)

SELECT
    hour_band,
    total_orders,
    ROUND(net_revenue, 2) AS net_revenue,
    ROUND(variable_contribution, 2)
        AS variable_contribution,

    CASE
        WHEN hour_band = 'Night'
        THEN 16 * 56 * 2300.0
        ELSE 0
    END AS store_cost,

    ROUND(
        variable_contribution -
        CASE
            WHEN hour_band = 'Night'
            THEN 16 * 56 * 2300.0
            ELSE 0
        END, 2
    ) AS total_contribution_margin,

    ROUND(
        (
            variable_contribution -
            CASE
                WHEN hour_band = 'Night'
                THEN 16 * 56 * 2300.0
                ELSE 0
            END
        ) / total_orders, 2
    ) AS cm_per_order

FROM band_summary;


-- =====================================================
-- Q7. IDENTIFY THE WORST-PERFORMING NIGHT CITY
-- =====================================================

WITH city_economics AS (
    SELECT
        o.city,
        COUNT(*) AS total_orders,

        SUM(
            0.22 * (o.gmv - o.discount)
            + o.delivery_fee
            - r.rider_cost_per_order
            - 7.0
        ) AS variable_contribution

    FROM clean_orders o
    JOIN rider_cost_by_hour r
        ON o.hour = r.hour

    WHERE LOWER(CAST(o.since_launch AS TEXT))
        IN ('true', '1')
      AND o.hour_band = 'Night'

    GROUP BY o.city
)

SELECT
    city,
    total_orders,
    ROUND(variable_contribution, 2)
        AS variable_contribution,

    4 * 56 * 2300.0 AS store_cost,

    ROUND(
        variable_contribution - (4 * 56 * 2300.0), 2
    ) AS total_contribution_margin,

    ROUND(
        (variable_contribution - (4 * 56 * 2300.0))
        / total_orders, 2
    ) AS cm_per_order

FROM city_economics
ORDER BY cm_per_order ASC
LIMIT 1;


-- =====================================================
-- Q8. NIGHT CUSTOMER REPEAT RATE
-- Repeat customer = Customer with more than one night order
-- =====================================================

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS night_order_count

    FROM clean_orders

    WHERE LOWER(CAST(since_launch AS TEXT))
        IN ('true', '1')
      AND hour_band = 'Night'

    GROUP BY customer_id
)

SELECT
    COUNT(*) AS total_night_customers,

    SUM(
        CASE
            WHEN night_order_count > 1 THEN 1
            ELSE 0
        END
    ) AS repeat_night_customers,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN night_order_count > 1 THEN 1
                ELSE 0
            END
        ) / COUNT(*), 2
    ) AS repeat_customer_rate

FROM customer_night_orders;


-- =====================================================
-- Q9. REFUND RATE: NIGHT VS DAY
-- Refunds are linked to their original delivered orders.
-- Numerator = unique refunded original orders.
-- Denominator = delivered orders in that hour band.
-- =====================================================

SELECT
    o.hour_band,

    COUNT(DISTINCT o.order_id) AS delivered_orders,

    COUNT(DISTINCT r.original_order_id)
        AS refunded_orders,

    ROUND(
        100.0 * COUNT(DISTINCT r.original_order_id)
        / COUNT(DISTINCT o.order_id), 2
    ) AS refund_rate_percentage

FROM clean_orders o

LEFT JOIN clean_refunds r
    ON o.order_id = r.original_order_id
    AND LOWER(CAST(r.since_launch AS TEXT))
        IN ('true', '1')

WHERE LOWER(CAST(o.since_launch AS TEXT))
    IN ('true', '1')

GROUP BY o.hour_band;


-- =====================================================
-- Q10. COUNT DUPLICATE ORDER ROWS IN RAW DATA
-- Duplicate rows = Total raw rows - Unique order IDs
-- =====================================================

SELECT
    COUNT(*) AS raw_total_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id)
        AS duplicate_rows
FROM raw_orders;


-- =====================================================
-- Q11. COUNT RAW UTC TIMESTAMPS
-- UTC timestamp strings end with Z.
-- =====================================================

SELECT
    COUNT(*) AS total_raw_orders,

    SUM(
        CASE
            WHEN created_at LIKE '%Z' THEN 1
            ELSE 0
        END
    ) AS utc_timestamp_count

FROM raw_orders;


-- =====================================================
-- Q12. EXPERIMENT ANALYSIS
-- Compare control and free_delivery groups.
-- Include customers with zero night orders.
-- =====================================================

WITH night_order_economics AS (

    SELECT
        o.customer_id,
        COUNT(DISTINCT o.order_id) AS night_orders,

        SUM(
            0.22 * (o.gmv - o.discount)
            + o.delivery_fee
            - r.rider_cost_per_order
            - 7.0
        ) AS variable_contribution

    FROM clean_orders o

    JOIN rider_cost_by_hour r
        ON o.hour = r.hour

    WHERE LOWER(CAST(o.since_launch AS TEXT))
        IN ('true', '1')
      AND o.hour_band = 'Night'

    GROUP BY o.customer_id
),

customer_experiment AS (

    SELECT
        a.customer_id,
        a.experiment_group,

        COALESCE(n.night_orders, 0) AS night_orders,

        COALESCE(n.variable_contribution, 0)
            AS variable_contribution

    FROM experiment_assignment a

    LEFT JOIN night_order_economics n
        ON a.customer_id = n.customer_id
)

SELECT
    experiment_group,

    COUNT(DISTINCT customer_id) AS assigned_users,

    SUM(night_orders) AS total_night_orders,

    SUM(
        CASE WHEN night_orders > 0 THEN 1 ELSE 0 END
    ) AS converted_users,

    ROUND(
        100.0 * SUM(
            CASE WHEN night_orders > 0 THEN 1 ELSE 0 END
        ) / COUNT(*), 2
    ) AS conversion_percentage,

    ROUND(
        1.0 * SUM(night_orders) / COUNT(*), 4
    ) AS night_orders_per_assigned_user,

    ROUND(
        SUM(variable_contribution) / COUNT(*), 2
    ) AS contribution_per_assigned_user,

    ROUND(
        SUM(variable_contribution)
        / NULLIF(SUM(night_orders), 0), 2
    ) AS contribution_per_order

FROM customer_experiment

GROUP BY experiment_group;


