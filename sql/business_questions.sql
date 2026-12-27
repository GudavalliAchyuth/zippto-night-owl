-- Zippto Night Owl - Business Questions
-- Execute from the project root directory.
-- Requires the original and cleaned datasets.

CREATE OR REPLACE VIEW orders AS
SELECT *
FROM read_parquet('data/cleaned/cleaned_orders.parquet');

CREATE OR REPLACE VIEW customers AS
SELECT *
FROM read_csv_auto('data/cleaned/customers.csv');

CREATE OR REPLACE VIEW stores AS
SELECT *
FROM read_csv_auto('data/cleaned/stores.csv');

CREATE OR REPLACE VIEW riders AS
SELECT *
FROM read_csv_auto('data/cleaned/riders.csv');

CREATE OR REPLACE VIEW experiment AS
SELECT *
FROM read_csv_auto('data/cleaned/experiment_assignment.csv');

CREATE OR REPLACE VIEW rider_costs AS
SELECT *
FROM read_csv_auto('data/cleaned/cost_rider_by_hour.csv');

CREATE OR REPLACE VIEW raw_orders AS
SELECT *
FROM read_csv_auto(
    'data/raw/orders.csv',
    types={'created_at': 'VARCHAR'}
);

-- Supporting SQL Views

CREATE VIEW post_launch_orders AS SELECT * FROM orders WHERE (created_at_ist >= CAST('2026-09-28 00:00:00' AS TIMESTAMP));

CREATE VIEW night_orders AS SELECT * FROM post_launch_orders WHERE (("hour" >= 0) AND ("hour" < 4));

CREATE VIEW day_orders AS SELECT * FROM post_launch_orders WHERE (("hour" >= 4) AND ("hour" < 24));

CREATE VIEW order_economics AS SELECT o.*, ((0.22 * (o.gmv - o.discount)) + o.delivery_fee) AS Net_Revenue, r.rider_cost_per_order AS Rider_Cost, 7.0 AS Packaging_Cost, (r.rider_cost_per_order + 7.0) AS Variable_Cost, ((((0.22 * (o.gmv - o.discount)) + o.delivery_fee) - r.rider_cost_per_order) - 7.0) AS Variable_Contribution FROM (post_launch_orders AS o LEFT JOIN rider_costs AS r ON ((o."hour" = r."hour")));

CREATE VIEW scheduled_store_nights AS SELECT s.store_id, s.city, CAST(d.night_date AS DATE) AS night_date, 2300.0 AS Fixed_Cost FROM (stores AS s CROSS JOIN generate_series(CAST('2026-09-28' AS DATE), CAST('2026-11-22' AS DATE), CAST('1 day' AS INTERVAL)) AS d(night_date)) WHERE (s.night_enabled = true);

CREATE VIEW store_night_economics AS WITH daily_orders AS (SELECT store_id, CAST(created_at_ist AS DATE) AS night_date, count_star() AS Orders, sum(Net_Revenue) AS Net_Revenue, sum(Variable_Cost) AS Variable_Cost FROM order_economics WHERE ("hour" < 4) GROUP BY store_id, CAST(created_at_ist AS DATE)) SELECT s.store_id, s.city, s.night_date, COALESCE(o.Orders, 0) AS Orders, COALESCE(o.Net_Revenue, 0) AS Net_Revenue, COALESCE(o.Variable_Cost, 0) AS Variable_Cost, s.Fixed_Cost, ((COALESCE(o.Net_Revenue, 0) - COALESCE(o.Variable_Cost, 0)) - s.Fixed_Cost) AS Contribution_Margin FROM (scheduled_store_nights AS s LEFT JOIN daily_orders AS o ON (((s.store_id = o.store_id) AND (s.night_date = o.night_date))));

CREATE VIEW exact_unique_orders AS SELECT DISTINCT * FROM raw_orders;

CREATE VIEW normalized_raw_orders AS SELECT order_id, customer_id, store_id, rider_id, CASE  WHEN ((lower("trim"(city)) IN ('bengaluru', 'bangalore', 'blr'))) THEN ('Bengaluru') WHEN ((lower("trim"(city)) IN ('mumbai', 'bombay'))) THEN ('Mumbai') WHEN ((lower("trim"(city)) IN ('gurugram', 'gurgaon'))) THEN ('Gurugram') WHEN ((lower("trim"(city)) IN ('hyderabad', 'hyd'))) THEN ('Hyderabad') ELSE "trim"(city) END AS city, CASE  WHEN ((source_system = 'legacy_pos')) THEN (timezone('Asia/Kolkata', CAST(created_at AS TIMESTAMPTZ))) ELSE CAST(created_at AS TIMESTAMP) END AS created_at_ist, status, gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes, is_test FROM exact_unique_orders WHERE (is_test = false);

CREATE VIEW canonical_unique_orders AS SELECT DISTINCT * FROM normalized_raw_orders;

CREATE VIEW experiment_customer_orders AS WITH customer_orders AS (SELECT customer_id, count_star() AS Night_Orders FROM night_orders GROUP BY customer_id) SELECT e.customer_id, e.experiment_group, COALESCE(o.Night_Orders, 0) AS Night_Orders FROM (experiment AS e LEFT JOIN customer_orders AS o ON ((e.customer_id = o.customer_id)));

CREATE VIEW experiment_frequency AS SELECT experiment_group, count_star() AS Assigned_Customers, sum(CASE  WHEN ((Night_Orders > 0)) THEN (1) ELSE 0 END) AS Night_Customers, sum(Night_Orders) AS Night_Orders, avg(Night_Orders) AS Orders_Per_Assigned_User FROM experiment_customer_orders GROUP BY experiment_group;

-- Business Question Q1
SELECT COUNT(*) AS Total_Delivered_Orders
FROM orders
WHERE status = 'DELIVERED';

-- Business Question Q2
SELECT
    city,
    COUNT(*) AS Orders,
    ROUND(SUM(gmv), 2) AS GMV,
    ROUND(SUM(refund_amount), 2) AS Refunds,
    ROUND(SUM(gmv - refund_amount), 2) AS Net_GMV

FROM post_launch_orders

GROUP BY city

ORDER BY Net_GMV DESC;

-- Business Question Q3
SELECT
    COUNT(*) AS Total_Orders,

    SUM(
        CASE WHEN hour < 4 THEN 1 ELSE 0 END
    ) AS Night_Orders,

    ROUND(
        100.0 * SUM(
            CASE WHEN hour < 4 THEN 1 ELSE 0 END
        ) / COUNT(*),
        2
    ) AS Night_Order_Share

FROM post_launch_orders;

-- Business Question Q4
SELECT
    hour_band,
    COUNT(*) AS Orders,
    ROUND(SUM(gmv), 2) AS GMV,
    ROUND(AVG(gmv), 2) AS AOV

FROM post_launch_orders

GROUP BY hour_band

ORDER BY hour_band;

-- Business Question Q5
SELECT
    hour_band,
    COUNT(*) AS Total_Orders,

    SUM(
        CASE
            WHEN delivered_minutes <= promised_minutes
            THEN 1 ELSE 0
        END
    ) AS On_Time_Orders,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN delivered_minutes <= promised_minutes
                THEN 1 ELSE 0
            END
        ) / COUNT(*),
        2
    ) AS On_Time_Rate

FROM post_launch_orders

GROUP BY hour_band

ORDER BY hour_band;

-- Business Question Q6
WITH profitability AS (

    SELECT
        'Day' AS Hour_Band,
        COUNT(*) AS Orders,
        SUM(Net_Revenue) AS Net_Revenue,
        SUM(Variable_Cost) AS Variable_Cost,
        0 AS Fixed_Cost,
        SUM(Variable_Contribution) AS Contribution_Margin

    FROM order_economics

    WHERE hour >= 4

    UNION ALL

    SELECT
        'Night',
        SUM(Orders),
        SUM(Net_Revenue),
        SUM(Variable_Cost),
        SUM(Fixed_Cost),
        SUM(Contribution_Margin)

    FROM store_night_economics
)

SELECT
    Hour_Band,
    Orders,
    ROUND(Net_Revenue, 2) AS Net_Revenue,
    ROUND(Variable_Cost, 2) AS Variable_Cost,
    ROUND(Fixed_Cost, 2) AS Fixed_Cost,

    ROUND(
        Contribution_Margin, 2
    ) AS Contribution_Margin,

    ROUND(
        Contribution_Margin / NULLIF(Orders, 0),
        2
    ) AS Margin_Per_Order

FROM profitability

ORDER BY Hour_Band;

-- Business Question Q7
SELECT
    city,
    SUM(Orders) AS Night_Orders,

    ROUND(
        SUM(Net_Revenue), 2
    ) AS Net_Revenue,

    ROUND(
        SUM(Variable_Cost), 2
    ) AS Variable_Cost,

    ROUND(
        SUM(Fixed_Cost), 2
    ) AS Fixed_Cost,

    ROUND(
        SUM(Contribution_Margin), 2
    ) AS Contribution_Margin,

    ROUND(
        SUM(Contribution_Margin) /
        NULLIF(SUM(Orders), 0),
        2
    ) AS Margin_Per_Order

FROM store_night_economics

GROUP BY city

ORDER BY
    SUM(Contribution_Margin) /
    NULLIF(SUM(Orders), 0);

-- Business Question Q8
WITH customer_night_orders AS (

    SELECT
        customer_id,
        COUNT(*) AS Night_Orders

    FROM night_orders

    GROUP BY customer_id
)

SELECT
    COUNT(*) AS Night_Customers,

    SUM(
        CASE WHEN Night_Orders >= 2
        THEN 1 ELSE 0 END
    ) AS Repeat_Customers,

    SUM(
        CASE WHEN Night_Orders = 1
        THEN 1 ELSE 0 END
    ) AS Single_Order_Customers,

    ROUND(
        100.0 * SUM(
            CASE WHEN Night_Orders >= 2
            THEN 1 ELSE 0 END
        ) / COUNT(*),
        2
    ) AS Repeat_Rate

FROM customer_night_orders;

-- Business Question Q9
SELECT
    hour_band,
    COUNT(*) AS Orders,
    ROUND(SUM(gmv), 2) AS GMV,
    ROUND(SUM(refund_amount), 2) AS Refunds,

    ROUND(
        100.0 * SUM(refund_amount) /
        NULLIF(SUM(gmv), 0),
        2
    ) AS Refund_Rate

FROM post_launch_orders

GROUP BY hour_band

ORDER BY hour_band;

-- Business Question Q10
WITH duplicate_counts AS (

    SELECT

        (SELECT COUNT(*) FROM raw_orders) -
        (SELECT COUNT(*) FROM exact_unique_orders)
            AS Exact_Duplicates,

        (SELECT COUNT(*) FROM normalized_raw_orders) -
        (SELECT COUNT(*) FROM canonical_unique_orders)
            AS Canonical_Duplicates
)

SELECT
    Exact_Duplicates,
    Canonical_Duplicates,

    Exact_Duplicates + Canonical_Duplicates
        AS Total_Duplicates_Removed

FROM duplicate_counts;

-- Business Question Q11
SELECT
    COUNT(*) AS Raw_Records,

    SUM(
        CASE
            WHEN RIGHT(TRIM(created_at), 1) = 'Z'
            THEN 1 ELSE 0
        END
    )::BIGINT AS UTC_Records,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN RIGHT(TRIM(created_at), 1) = 'Z'
                THEN 1 ELSE 0
            END
        ) / COUNT(*),
        2
    ) AS UTC_Percentage

FROM raw_orders;

-- Business Question Q12
WITH group_frequency AS (

    SELECT

        MAX(
            CASE
                WHEN experiment_group = 'control'
                THEN Orders_Per_Assigned_User
            END
        ) AS Control_Frequency,

        MAX(
            CASE
                WHEN experiment_group = 'free_delivery'
                THEN Orders_Per_Assigned_User
            END
        ) AS Free_Delivery_Frequency

    FROM experiment_frequency
)

SELECT
    ROUND(Control_Frequency, 6)
        AS Control_Orders_Per_User,

    ROUND(Free_Delivery_Frequency, 6)
        AS Free_Delivery_Orders_Per_User,

    ROUND(
        100.0 * (
            Free_Delivery_Frequency - Control_Frequency
        ) / NULLIF(Control_Frequency, 0),
        2
    ) AS Percentage_Lift

FROM group_frequency;
