<!-- Generated from README.template.md by scripts/report.py; every number comes from results/summary.json. -->
# Procurement Red Flags in SQL

**Business question:** when public bodies in Ukraine buy energy, where is competition weak, and what does a missing second bidder cost?

## Answer: for gas, {{gas_nobody}} of contracts followed a tender nobody entered

**For most gas contracts the buyers report the same story: they held a tender, no bid came, and they then signed directly.** Across all energy, {{direct_share}} of the {{contracts}} contracts signed in October 2025 were direct, but {{d_empty}} of those came after a tender without bids and {{d_small}} were
purchases with no stated reason, nearly all up to UAH 100,000. The reason is what the buyer entered,
but the official portal points the same way: {{f_gas}} gas tenders opened in September and October 2025 ended without a winner and only {{c_gas}} were completed.

**Second finding:** where bids did come, {{single}} of {{tenders}} tenders ({{single_share}}) had a single bidder. Their price was {{saving_one}} below the buyer's
expected value (median), against {{saving_many}} with two or more bidders.

> **A red flag is a reason to look, not evidence of corruption or of any wrongdoing.** Direct contracts are legal in the listed cases, and wartime
> rules widen them. No buyer, supplier or person is named anywhere in this project.

## What I would recommend

1. **Gas:** ask suppliers why they stay away before asking buyers for more tenders. Most of these buyers already held one.
2. **Electricity:** this is where competition works, so start reviews with its single-bid tenders (behind {{electricity_one}} of electricity contracts).
3. **After signing:** review price rises separately. {{rise_index}} of them follow a market index written into the contract; read the others first.

![What happened before each contract, by type of energy](results/before_each_contract.png)

## What happened to each contract

| | Contracts | Two or more bidders | One bidder | Tender held, nobody came | No tender held |
|---|---|---|---|---|---|
| Electricity | {{electricity_n}} | {{electricity_two}} | {{electricity_one}} | {{electricity_nobody}} | {{electricity_none}} |
| Gas | {{gas_n}} | {{gas_two}} | {{gas_one}} | {{gas_nobody}} | {{gas_none}} |
| Heat | {{heat_n}} | {{heat_two}} | {{heat_one}} | {{heat_nobody}} | {{heat_none}} |

## What a second bidder is worth

| Bidders | Tenders | Price below the buyer's expected value (median) |
|---|---|---|
| 1 | {{g1_n}} | {{g1}} |
| 2 | {{g2_n}} | {{g2}} |
| 3 or 4 | {{g3_n}} | {{g3}} |
| 5 or more | {{g5_n}} | {{g5}} |

## The indicators

Named after the [Open Contracting Partnership's red-flag guide](https://www.open-contracting.org/resources/red-flags-in-public-procurement-a-guide-to-using-data-to-detect-and-mitigate-risks/) (2024).

| Code | Indicator | Checked | Flagged |
|---|---|---|---|
| R018 | Single bid received | {{tenders}} tenders | {{single_share}} |
| R013 | No competitive procedure | {{contracts}} contracts | {{direct_share}} |
| R014 | Under 3 days to prepare a bid | {{short_checked}} tenders | {{short_share}} |
| R069 | Unit price raised by an amendment | {{rise_checked}} contracts | {{rise_share}} |

## Data model

```mermaid
erDiagram
    dim_method ||--o{ fct_contract : "awarded by"
    dim_reason ||--o{ fct_contract : "why no tender"
    dim_region ||--o{ fct_contract : "buyer's region"
    fct_tender ||--o{ fct_contract : "competitive ones only"
    fct_contract { varchar contract_id PK
                   varchar method_type FK
                   varchar reason_code FK
                   varchar region FK
                   int bidders
                   double expected_net
                   double awarded_net
                   double unit_price_now }
    dim_method { varchar method_type PK
                 varchar competition }
    dim_reason { varchar reason_code PK
                 varchar legal_reference }
```

`seeds` holds a small Ukrainian to English dictionary (regions, tender types, legal reasons). `staging` reads the nested records, `marts` holds the star
schema, `analysis` answers the questions.

## Queries worth reading

**[price_drop_by_bidders.sql](models/analysis/price_drop_by_bidders.sql)**: what a second bidder is worth, compared without VAT.
**[why_direct.sql](models/analysis/why_direct.sql)**: separates "nobody came" from "the buyer did not ask".
**[fct_contract.sql](models/marts/fct_contract.sql)**: compares unit prices at award and now, only where item and unit are the same.

```sql
median(1 - awarded_net / expected_net) as median_saving
```

## How it was checked

- **Against the official portal:** it lists {{listed}} contracts for the month; {{received}} were received and {{missing}} are missing.
  The {{contracts}} used here leave out {{cancelled}} that were cancelled later.
- **Against the portal's own list of failed tenders:** among tenders opened in September and October 2025, {{f_gas}} for gas ended without a winner and {{c_gas}}
  were completed. For electricity it is the other way round: {{f_el}} and {{c_el}}. Counted on {{f_on}} by `scripts/portal_failed_tenders.py`; "without a
  winner" also covers tenders where every bid was rejected, and tenders open for more than 7 to 12 days are not counted.
- **Against the state auditor:** Ukraine's Accounting Chamber reports one participant in 81.8% of open tenders under the wartime rules in 2025, for all goods.
  For energy this project finds {{m_open_tender_wartime_rules}} of {{m_open_tender_wartime_rules_n}} (95% range {{m_open_tender_wartime_rules_range}}). The scope differs, so this is a comparison of size, not a match.
- **Same kind of tender:** within electricity bought through the e-catalogue the gap stays: {{same_one}} with one bidder, {{same_more}} with more.
- **Broken on purpose:** `scripts/negative_control.sh` loses records, removes bids and adds an unknown legal reason. A different test catches each.

## Limits

- The saving is measured against the buyer's own estimate, which can be too high or too low. The link with the number of bidders is not proof of cause.
- One month and three energy codes. October is the start of the heating season, so other months may differ.
- Tenders that ended without any contract are not in the data. Failed tenders are seen only through the direct contract that followed.
- The legal reason is what the buyer entered. Nobody checked here whether it was justified. Failed tenders were compared as totals, not
  matched one by one to the contracts.
- One empty tender can lead to more than one direct contract, so {{gas_nobody}} is a share of contracts, not of tenders.
- Some wartime purchases are hidden or partly hidden for security.
- Two very large contracts make up {{top2}} of the total value, so results are given as counts and medians.
- The table on bidders leaves out {{no_price}} tenders with several lots or a price that cannot be compared with the expected value.

## Run it (Python 3.11 or later)

```bash
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && uv tool install dbt-oss==2.0.15
python scripts/download.py                                    # slow on purpose: about 2.5 hours, can be stopped and resumed
dbt build --profiles-dir . && python scripts/report.py
```

## Data and licence

- [Prozorro](https://prozorro.gov.ua/), Ukraine's public procurement system, read through its open interface. Contracts signed in October 2025.
- The publisher has not declared a licence. Ukraine's law "On Access to Public Information" (Article 10-1) allows anyone to copy, publish and use open
  public data, also commercially, if the source is named.
- Changes: names, codes, contacts and free text were dropped while reading; bidders are only numbered. `data/sample` is a small extract whose official
  references are replaced by running numbers.
- Code: MIT.

Independent portfolio project by Kateryna Ipek. It is not affiliated with Prozorro and uses no employer's data or systems.
