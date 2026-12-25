-- Did we receive every contract the official portal lists for the month, and does the signing day agree?
with listed as (
    select unnest(json_keys(contracts)) as contract_ref
    from read_json('{{ var("data_dir") }}/contract_list.json', columns = {contracts: 'JSON', portal_totals: 'JSON'}, maximum_object_size = 50000000)
)
select
    count(*) as listed_on_portal,
    count(c.contract_ref) as received,
    count(*) - count(c.contract_ref) as missing,
    count(*) filter (where date_trunc('month', c.signed_date) = date '2025-10-01') as signed_in_october
from listed l
left join {{ ref('stg_contract') }} c using (contract_ref)
