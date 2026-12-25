-- Contracts without a stated reason should be the small ones allowed by law (under UAH 100,000). Allows 2% data entry errors.
select * from (
    select avg((expected_net > 100001)::int) as share_above from {{ ref('fct_contract') }} where reason_code = 'none_given'
) where share_above > 0.02
