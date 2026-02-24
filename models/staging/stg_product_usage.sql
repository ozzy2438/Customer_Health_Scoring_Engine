WITH daily_usage AS (
    SELECT * FROM {{ source('raw', 'product_usage') }}
),

-- 7-day and 30-day rolling metrics with WINDOW FUNCTIONS
rolling_metrics AS (
    SELECT
        customer_id,
        date,
        daily_active_users,
        features_used,
        api_calls,
        support_tickets,

        AVG(daily_active_users) OVER (
            PARTITION BY customer_id
            ORDER BY date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS dau_7d_avg,

        AVG(daily_active_users) OVER (
            PARTITION BY customer_id
            ORDER BY date
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS dau_30d_avg,

        SUM(support_tickets) OVER (
            PARTITION BY customer_id
            ORDER BY date
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS tickets_30d_total,

        AVG(features_used) OVER (
            PARTITION BY customer_id
            ORDER BY date
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS features_30d_avg

    FROM daily_usage
)

SELECT * FROM rolling_metrics
