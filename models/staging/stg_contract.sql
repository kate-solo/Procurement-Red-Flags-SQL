-- One row per contract: value and quantity when awarded, and as they stand now after any changes.
with raw as (
    select distinct k as contract
    from read_json('{{ var("data_dir") }}/records.jsonl', format = 'newline_delimited', maximum_object_size = 50000000,
                   columns = {ref: 'VARCHAR', tender: 'JSON', contracts: 'JSON'}) r, unnest(r.contracts::json[]) as x(k)
),
at_award as (
    select c ->> 'id' as contract_id, {{ net_amount("(c -> 'value')") }} as awarded_net
    from {{ ref('stg_tender') }} t, unnest(t.contracts_at_award::json[]) as x(c)
)
select
    contract ->> 'id' as contract_id,
    contract ->> 'contract_ref' as contract_ref,
    contract ->> 'tender_id' as tender_id,
    contract ->> 'status' as contract_status,
    ((contract ->> 'signed')::timestamptz at time zone 'Europe/Kyiv')::date as signed_date,
    a.awarded_net,
    {{ net_amount("(contract -> 'value')") }} as current_net,
    (contract -> 'items' ->> '$[0].quantity')::double as current_quantity,
    contract -> 'items' ->> '$[0].unit_code' as current_unit_code,
    json_array_length(contract -> 'items') as current_item_count,
    contract -> 'changes' as changes
from raw
left join at_award a on a.contract_id = (contract ->> 'id')
