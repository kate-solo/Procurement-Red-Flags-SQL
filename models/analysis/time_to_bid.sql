-- Is the time to prepare a bid short, and do short tenders attract fewer bidders?
select
    m.method,
    case when f.days_open < 3 then 'under 3 days' when f.days_open < 7 then '3 to 7 days' when f.days_open < 10 then '7 to 10 days' else '10 days or more' end as time_open,
    count(*) as tenders,
    avg((f.bidders = 1)::int) as single_bid_share,
    median(f.bidders) as median_bidders,
    min(f.days_open) as shortest_days
from {{ ref('fct_tender') }} f
join {{ ref('dim_method') }} m using (method_type)
group by all
