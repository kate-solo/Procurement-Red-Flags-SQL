-- Where is competition weak? Three layers: awarded without a tender, tender with one bidder, tender with several bidders.
select
    coalesce(energy, 'All energy') as energy,
    count(*) as contracts,
    sum(awarded_net) / 1e6 as value_uah_m,
    avg((competition = 'Direct')::int) as direct_share,
    sum(awarded_net) filter (where competition = 'Direct') / sum(awarded_net) as direct_share_of_value,
    count(distinct tender_id) filter (where bidders >= 1) as tenders,
    count(distinct tender_id) filter (where bidders = 1) as single_bid_tenders,
    count(distinct tender_id) filter (where bidders = 1) / nullif(count(distinct tender_id) filter (where bidders >= 1), 0) as single_bid_share,
    avg((coalesce(bidders, 0) >= 2)::int) as share_with_two_or_more_bidders
from {{ ref('fct_contract') }}
group by rollup (energy)
