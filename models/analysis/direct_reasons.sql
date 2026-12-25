-- Why was there no tender? Separates "nobody came" from "the buyer did not ask".
select
    r.reason_group,
    r.reason,
    count(*) as contracts,
    count(*) / sum(count(*)) over () as share_of_direct,
    sum(f.awarded_net) / sum(sum(f.awarded_net)) over () as share_of_direct_value,
    median(f.awarded_net) as median_value_uah
from {{ ref('fct_contract') }} f
join {{ ref('dim_reason') }} r using (reason_code)
where f.competition = 'Direct'
group by all
