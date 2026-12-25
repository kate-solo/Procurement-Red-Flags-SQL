-- Every legal reason in the data must be in the dictionary.
select contract_id from {{ ref('fct_contract') }} where reason_code = 'unlisted'
