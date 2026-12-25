-- One line per indicator, named after the Open Contracting Partnership guide (2024). A flag is a reason to look, not proof.
select 'R018' as guide_code, 'Single bid received' as indicator, 'tenders' as unit, count(*) as checked, count(*) filter (where bidders = 1) as flagged
from {{ ref('fct_tender') }}
union all
select 'R013', 'Contracts without a competitive procedure', 'contracts', count(*), count(*) filter (where competition = 'Direct') from {{ ref('fct_contract') }}
union all
select 'R014', 'Shortest time to bid (under 3 days)', 'tenders', count(*), count(*) filter (where days_open < 3) from {{ ref('fct_tender') }}
union all
select 'R069', 'Unit price raised by an amendment after signing', 'contracts', count(*) filter (where unit_price_at_award > 0 and unit_price_now > 0),
    count(*) filter (where has_price_ground and unit_price_now / nullif(unit_price_at_award, 0) > 1.01)
from {{ ref('fct_contract') }}
