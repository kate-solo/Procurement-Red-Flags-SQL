-- One row per competitive tender that ended with a contract. A tender with several lots can lead to several contracts, so contracts cannot be counted as tenders.
select tender_id, any_value(method_type) as method_type, any_value(energy) as energy, any_value(bidders) as bidders,
    any_value(days_open) as days_open, any_value(lot_count) as lot_count, any_value(expected_net) as expected_net,
    sum(awarded_net) as awarded_net, count(*) as contracts
from {{ ref('fct_contract') }}
where competition = 'Competitive' and bidders >= 1
group by tender_id
