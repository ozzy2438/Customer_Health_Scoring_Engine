-- Custom dbt test: every customer in product usage must exist in HubSpot companies.
-- A non-empty result means orphan customers exist → test fails.

SELECT
    pu.customer_id
FROM {{ ref('stg_product_usage') }} pu
LEFT JOIN {{ ref('stg_hubspot_companies') }} hc
    ON pu.customer_id = hc.company_id
WHERE hc.company_id IS NULL
GROUP BY pu.customer_id
