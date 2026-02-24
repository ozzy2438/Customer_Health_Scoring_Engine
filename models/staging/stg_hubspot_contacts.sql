WITH source AS (
    SELECT * FROM {{ source('raw', 'hubspot_contacts') }}
),

renamed AS (
    SELECT
        CAST(properties__hs_object_id AS INTEGER)   AS contact_id,
        properties__firstname                        AS first_name,
        properties__lastname                         AS last_name,
        properties__email                            AS email,
        properties__lifecyclestage                   AS lifecycle_stage,
        properties__jobtitle                         AS job_title,

        CAST(
            associations__companies__results[1]['id'] AS INTEGER
        )                                            AS company_id,

        _loaded_at

    FROM source
    WHERE properties__hs_object_id IS NOT NULL
)

SELECT * FROM renamed
