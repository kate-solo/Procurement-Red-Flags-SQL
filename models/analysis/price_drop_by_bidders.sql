-- What is a second bidder worth? Saving = how far the winning price is below the buyer's expected value.
select
    case when bidders = 1 then '1 bidder' when bidders = 2 then '2 bidders' when bidders <= 4 then '3-4 bidders' else '5 or more' end as bidder_group,
    count(*) as tenders,
    median(1 - awarded_net / expected_net) as median_saving,
    avg(1 - awarded_net / expected_net) as avg_saving,
    1 - sum(awarded_net) / sum(expected_net) as value_weighted_saving
from {{ ref('fct_tender') }}
where lot_count <= 1 and expected_net > 0 and awarded_net between 0.05 * expected_net and 1.05 * expected_net
group by rollup (bidder_group)
