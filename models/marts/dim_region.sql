-- Region of the buyer, in English.
select distinct region from {{ ref('dict_region') }} union all select 'Not stated'
