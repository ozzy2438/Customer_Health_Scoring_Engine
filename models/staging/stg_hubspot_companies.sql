WITH source AS (
    SELECT * FROM {{ source('raw', 'hubspot_companies') }}
),

renamed AS (
    SELECT
        CAST(properties__hs_object_id AS INTEGER)   AS company_id,
        properties__name                             AS company_name,
        properties__domain                           AS domain,
        properties__industry                         AS industry,
        CAST(properties__numberofemployees AS INTEGER) AS employee_count,
        CAST(properties__annualrevenue AS DECIMAL(15, 2)) AS annual_revenue,
        properties__hs_lead_status                   AS lead_status,
        _loaded_at

    FROM source
    WHERE properties__hs_object_id IS NOT NULL
)

SELECT * FROM renamed
