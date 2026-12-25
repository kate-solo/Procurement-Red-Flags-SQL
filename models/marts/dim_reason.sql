-- The legal reason given for a contract without a tender.
select reason_code, reason, reason_group, legal_reference from {{ ref('dict_reason') }}
union all select 'not_applicable', 'Competitive procedure', 'Competitive procedure', null
union all select 'unlisted', 'Reason not in the dictionary', 'Other legal reason', null
