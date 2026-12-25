-- Does weak competition depend on the region? Regions with few contracts are left out.
select
    region,
    count(*) as contracts,
    avg((competition = 'Direct')::int) as direct_share,
    avg((b >= 2)::int) as share_with_two_or_more_bidders,
    avg((reason_code in ('openUnsuccessful', 'marketUnsuccessful', 'belowThresholdUnsuccessful'))::int) as share_nobody_came
from (select *, coalesce(bidders, 0) as b from {{ ref('fct_contract') }})
group by region
having count(*) >= 30
