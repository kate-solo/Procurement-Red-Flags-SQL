-- How the contract was awarded.
select method_type, method, competition from {{ ref('dict_method') }}
