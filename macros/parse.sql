{# Money without VAT, so prices with and without the tax flag can be compared (standard rate 20%). #}
{% macro net_amount(j) %}
    coalesce(
        nullif(({{ j }} ->> 'amountNet')::double, 0),
        ({{ j }} ->> 'amount')::double / case when ({{ j }} ->> 'valueAddedTaxIncluded')::boolean then 1.2 else 1 end
    )
{% endmacro %}

{# 95% range for a share (Wilson), because some groups are small. #}
{% macro share_low(k, n) %}
    (({{ k }} + 1.92) / ({{ n }} + 3.84) - 1.96 * sqrt({{ k }}::double * ({{ n }} - {{ k }}) / {{ n }} + 0.96) / ({{ n }} + 3.84))
{% endmacro %}
{% macro share_high(k, n) %}
    (({{ k }} + 1.92) / ({{ n }} + 3.84) + 1.96 * sqrt({{ k }}::double * ({{ n }} - {{ k }}) / {{ n }} + 0.96) / ({{ n }} + 3.84))
{% endmacro %}
