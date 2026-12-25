-- At most 0.5% of the contracts listed on the portal may be missing. The portal's month can differ from the Kyiv
-- calendar by a day, so the same small share may carry a signing date just outside October.
{{ config(tags=['full_data']) }}
select * from {{ ref('check_against_portal') }} where missing > 0.005 * listed_on_portal or received - signed_in_october > 0.005 * listed_on_portal
