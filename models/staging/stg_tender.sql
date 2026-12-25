-- One row per procurement. Ukrainian field values are kept here and translated later through the dictionary tables.
with raw as (
    select tender
    from read_json('{{ var("data_dir") }}/records.jsonl', format = 'newline_delimited', maximum_object_size = 50000000,
                   columns = {ref: 'VARCHAR', tender: 'JSON', contracts: 'JSON'})
    where tender is not null and json_type(tender) = 'OBJECT'
)
select
    tender ->> 'id' as tender_id,
    tender ->> 'method_type' as method_type,
    tender ->> 'status' as tender_status,
    coalesce(tender ->> 'cause_code', tender ->> 'cause') as reason_code,
    tender ->> 'buyer_region_uk' as region_uk,
    (tender ->> 'tender_start')::timestamptz as open_from,
    (tender ->> 'tender_end')::timestamptz as open_until,
    {{ net_amount("(tender -> 'value')") }} as expected_net,
    tender -> 'items' ->> '$[0].cpv' as cpv,
    json_array_length(tender -> 'items') as item_count,
    (tender -> 'items' ->> '$[0].quantity')::double as quantity,
    tender -> 'items' ->> '$[0].unit_code' as unit_code,
    json_array_length(tender -> 'lots') as lot_count,
    tender -> 'bids' as bids,
    tender -> 'awards' as awards,
    tender -> 'contracts' as contracts_at_award
from raw
qualify row_number() over (partition by tender ->> 'id' order by tender ->> 'status') = 1
