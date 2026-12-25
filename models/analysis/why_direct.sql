-- Direct contracts in three groups that mean very different things. The reason is what the buyer entered.
select
    coalesce(f.energy, 'All energy') as energy,
    count(*) as direct_contracts,
    avg((r.reason_group = 'No bids came')::int) as share_after_empty_tender,
    avg((f.reason_code = 'none_given')::int) as share_small_without_reason,
    avg((f.reason_code = 'none_given' and f.expected_net <= 100001)::int) / nullif(avg((f.reason_code = 'none_given')::int), 0) as small_ones_up_to_100k,
    avg((r.reason_group <> 'No bids came' and f.reason_code <> 'none_given')::int) as share_other_reason
from {{ ref('fct_contract') }} f join {{ ref('dim_reason') }} r using (reason_code)
where f.competition = 'Direct'
group by rollup (f.energy)
