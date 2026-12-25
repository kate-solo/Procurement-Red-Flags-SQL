-- How often does only one bidder come, by type of tender? The range shows how certain the share is.
with counted as (
    select coalesce(m.method, 'All tenders') as method, count(*) as tenders, sum((f.bidders = 1)::int)::int as single_bid,
        avg(f.bidders) as avg_bidders
    from {{ ref('fct_tender') }} f
    join {{ ref('dim_method') }} m using (method_type)
    group by rollup (m.method)
)
select *, single_bid / tenders as single_bid_share, {{ share_low('single_bid', 'tenders') }} as share_low, {{ share_high('single_bid', 'tenders') }} as share_high
from counted
