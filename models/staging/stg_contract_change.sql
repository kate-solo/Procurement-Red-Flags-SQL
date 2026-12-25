-- One row per amendment and legal ground. One amendment can use several grounds.
select
    c.contract_id,
    row_number() over (partition by c.contract_id order by h ->> 'signed') as change_no,
    g as ground,
    (h ->> 'signed')::timestamptz::date as changed_on
from {{ ref('stg_contract') }} c, unnest(c.changes::json[]) as x(h), unnest((h -> 'types')::varchar[]) as y(g)
where (h ->> 'status') = 'active'
