-- One row per bid. Bidders are only numbered within a tender; names and codes were dropped during download.
select t.tender_id, b ->> 'id' as bid_id, (b ->> 'bidder_no')::int as bidder_no, b ->> 'status' as bid_status
from {{ ref('stg_tender') }} t, unnest(t.bids::json[]) as x(b)
