-- A signed competitive contract must have at least one bidder, and a direct one must have none recorded.
select contract_id from {{ ref('fct_contract') }} where (competition = 'Competitive' and bidders < 1) or (competition = 'Direct' and bidders is not null)
