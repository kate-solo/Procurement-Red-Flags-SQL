-- After signing, did the unit price go up? Many contracts follow the market index by design, so a rise is a flag, not a fault.
with priced as (
    select *, unit_price_now / unit_price_at_award - 1 as unit_price_change
    from {{ ref('fct_contract') }}
    where unit_price_at_award > 0 and unit_price_now > 0
)
select
    coalesce(energy, 'All energy') as energy,
    coalesce(competition, 'All') as competition,
    count(*) as contracts,
    avg(has_price_ground::int) as share_with_price_amendment,
    avg((has_price_ground and unit_price_change > 0.01)::int) as share_with_price_rise,
    median(unit_price_change) filter (where has_price_ground and unit_price_change > 0.01) as median_rise,
    avg(has_index_ground::int) filter (where has_price_ground and unit_price_change > 0.01) as share_of_rises_index_linked
from priced
group by grouping sets ((energy), (competition), ())
