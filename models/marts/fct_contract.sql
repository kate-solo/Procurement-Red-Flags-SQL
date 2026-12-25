-- One row per signed energy contract: how it was awarded, how many bidders came, what it cost and how the price moved later.
with bidders as (
    select tender_id, count(distinct bidder_no) as bidders
    from {{ ref('stg_bid') }}
    where bid_status in ('active', 'unsuccessful')
    group by tender_id
),
price_grounds as (
    select contract_id,
        count(distinct change_no) as amendments,
        bool_or(ground in ('itemPriceVariation', 'itemPriceChange', 'externalIndicators')) as has_price_ground,
        bool_or(ground = 'externalIndicators') as has_index_ground
    from {{ ref('stg_contract_change') }}
    group by contract_id
)
select
    c.contract_id,
    c.tender_id,
    c.signed_date,
    e.energy,
    coalesce(r.region, 'Not stated') as region,
    t.method_type,
    m.competition,
    case when m.competition = 'Competitive' then 'not_applicable'
         when t.reason_code is null then 'none_given'
         when d.reason_code is null then 'unlisted'
         else t.reason_code end as reason_code,
    c.contract_status,
    t.lot_count,
    case when m.competition = 'Competitive' then coalesce(b.bidders, 0) end as bidders,
    case when m.competition = 'Competitive' then date_diff('hour', t.open_from, t.open_until) / 24.0 end as days_open,
    t.expected_net,
    c.awarded_net,
    c.current_net,
    coalesce(p.amendments, 0) as amendments,
    coalesce(p.has_price_ground, false) as has_price_ground,
    coalesce(p.has_index_ground, false) as has_index_ground,
    -- unit prices only where one item with the same unit exists at both moments
    case when t.item_count = 1 and c.current_item_count = 1 and t.unit_code = c.current_unit_code and t.quantity > 0
         then c.awarded_net / t.quantity end as unit_price_at_award,
    case when t.item_count = 1 and c.current_item_count = 1 and t.unit_code = c.current_unit_code and c.current_quantity > 0
         then c.current_net / c.current_quantity end as unit_price_now
from {{ ref('stg_contract') }} c
join {{ ref('stg_tender') }} t using (tender_id)
join {{ ref('dict_energy') }} e on e.cpv_prefix = left(t.cpv, 4)
left join {{ ref('dict_region') }} r using (region_uk)
left join {{ ref('dict_method') }} m using (method_type)
left join {{ ref('dict_reason') }} d on d.reason_code = t.reason_code
left join bidders b using (tender_id)
left join price_grounds p using (contract_id)
where c.contract_status <> 'cancelled'
