-- The whole picture in four outcomes: real competition, one bidder, nobody came, or no tender was required.
select
    coalesce(energy, 'All energy') as energy,
    case when bidders >= 2 then '1 Two or more bidders'
         when bidders = 1 then '2 One bidder'
         when r.reason_group = 'No bids came' then '3 Tender held, nobody came'
         else '4 No tender held' end as outcome,
    count(*) as contracts,
    count(*) / sum(count(*)) over (partition by coalesce(energy, 'All energy')) as share
from {{ ref('fct_contract') }}
join {{ ref('dim_reason') }} r using (reason_code)
where bidders is null or bidders >= 1
group by grouping sets ((energy, outcome), (outcome))
