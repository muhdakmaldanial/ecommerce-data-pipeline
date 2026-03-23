{#
    Macro: cents_to_dollars
    Purpose: Convert integer cents to decimal dollars.
    Usage: {{ cents_to_dollars('amount_cents') }} → amount_cents / 100.0
#}

{% macro cents_to_dollars(column_name) %}
    round(cast({{ column_name }} as numeric) / 100.0, 2)
{% endmacro %}


{#
    Macro: safe_divide
    Purpose: Division that returns 0 instead of error on divide-by-zero.
    Usage: {{ safe_divide('revenue', 'orders') }}
#}

{% macro safe_divide(numerator, denominator, precision=2) %}
    round(
        cast({{ numerator }} as numeric)
        / nullif(cast({{ denominator }} as numeric), 0),
        {{ precision }}
    )
{% endmacro %}


{#
    Macro: date_spine
    Purpose: Generate a continuous date series for gap-free time series reporting.
    Usage: {{ date_spine('2024-01-01', '2024-12-31') }}
#}

{% macro date_spine(start_date, end_date) %}
    generate_series(
        '{{ start_date }}'::date,
        '{{ end_date }}'::date,
        '1 day'::interval
    )
{% endmacro %}
