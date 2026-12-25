-- Every Ukrainian region name must have an English translation.
select region_uk, count(*) as n
from {{ ref('stg_tender') }} t
where coalesce(region_uk, '') <> '' and region_uk not in (select region_uk from {{ ref('dict_region') }})
group by 1
