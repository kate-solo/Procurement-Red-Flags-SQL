-- The four outcomes must cover each contract once.
select energy, sum(share) as total from {{ ref('outcome_by_energy') }} group by energy having abs(sum(share) - 1) > 0.000001
