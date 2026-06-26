# WPSR Analysis Framework

WPSR should be read as a fixed physical-balance chain, not as isolated inventory numbers.

## Interpretation Pattern

1. "Refineries operated at x% of operable capacity." - Start with refinery demand. High utilization means crude is being pulled into runs; crude draws under high utilization are more credible.
2. "U.S. crude oil production averaged x." - Check domestic supply. Higher production offsets draws; lower production amplifies them.
3. "U.S. crude oil net imports averaged x." - Check trade flow. Lower net imports or stronger exports tighten domestic balances.
4. "Commercial crude oil inventories decreased/increased by x." - This is the primary crude signal. Direction matters, but the five-year seasonal position decides strength.
5. "Cushing crude oil stocks changed by x." - Use Cushing to read WTI delivery-point tightness and nearby spread pressure.
6. "Total motor gasoline inventories changed by x." - Gasoline confirms whether summer driving demand is absorbing refinery output.
7. "Distillate fuel oil inventories changed by x." - Distillate reflects diesel, heating oil, industrial, and freight demand.
8. "Total products supplied over the last four-week period averaged x." - Demand should be read on four-week averages to avoid weekly noise.
9. "WTI, refined product spot prices, and retail fuel prices changed by x." - Prices validate or challenge the physical signal; they are not the cause of inventory changes.

## Dashboard Format

Use:

`"Official WPSR wording or official reporting formula" - investor interpretation`

The dashboard uses Chinese punctuation for display:

`“原文内容”——解读内容`

When a field is not yet connected to ETL, mark it as pending instead of inventing values.
