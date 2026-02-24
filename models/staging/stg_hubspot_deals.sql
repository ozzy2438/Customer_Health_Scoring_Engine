WITH source AS (
    SELECT * FROM {{ source('raw', 'hubspot_deals') }}
),

renamed AS (
    SELECT
        CAST(properties__hs_object_id AS INTEGER)   AS deal_id,
        properties__dealname                         AS deal_name,
        CAST(properties__amount AS DECIMAL(12, 2))  AS deal_amount,
        properties__dealstage                        AS deal_stage,

        -- Normalize HubSpot millisecond epoch timestamps
        TO_TIMESTAMP(
            CAST(properties__closedate AS BIGINT) / 1000
        )                                            AS close_date,

        -- Human-readable stage labels
        CASE properties__dealstage
            WHEN 'appointmentscheduled'   THEN 'Discovery'
            WHEN 'qualifiedtobuy'         THEN 'Qualified'
            WHEN 'presentationscheduled'  THEN 'Demo'
            WHEN 'decisionmakerboughtin'  THEN 'Negotiation'
            WHEN 'contractsent'           THEN 'Contract Sent'
            WHEN 'closedwon'              THEN 'Closed Won'
            WHEN 'closedlost'             THEN 'Closed Lost'
            ELSE properties__dealstage
        END                                          AS deal_stage_label,

        -- Associated company (first result)
        CAST(
            associations__companies__results[1]['id'] AS INTEGER
        )                                            AS customer_id,

        _loaded_at

    FROM source
    WHERE properties__hs_object_id IS NOT NULL
)

SELECT * FROM renamed
