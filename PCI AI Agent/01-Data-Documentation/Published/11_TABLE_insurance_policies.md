# 11_TABLE_insurance_policies
Table name: insurance_policies
Source table update frequency: Daily

## Metadata
1. Owner: PDS - PCI Analytics Team
2. Version: v1.3
3. Last reviewed date: 2026-08-09
4. Status: Published

## Background
1. This is a curated business table built from Aviva Auto and Home policy transaction data.
2. Despite the table name, each row represents a policy transaction event, not a unique policy.
3. The policy lifecycle is dynamic. A policy can be created, changed, renewed, cancelled, or reinstated across time, and multiple rows can exist for the same policy number.
4. Source-level deduplication was applied before this curated table was produced. The original source dedup keys are not guaranteed to exist in the final published table and should not be reconstructed here unless separately documented.
5. This table contains Aviva-era policy transactions only. Aviva began sharing data on 2025-01-22, and the earliest transaction currently observed in this table is 2024-11-18. Earlier Hub-era business is not represented here.

## Table Purpose
1. This table stores PCI policy transaction data for policy lifecycle analysis.
2. It supports premium analysis, renewal analysis, cancellation analysis, tenure analysis, and distinct-policy portfolio views.

## Scope Rules
1. `insurance_policies` contains policy transaction records only.
2. A row is not a policy-level record and must not be interpreted as one policy per row.
3. Renewals and post-bind policy changes are included in this table.
4. `writtenPremiumAmount` reflects transaction-level written premium, not a pre-aggregated policy-total premium field.
5. Customer geography is Canada.
6. Quebec should generally not appear because Aviva does not market in Quebec.
7. Some rows may contain missing or non-standard province values from source (for example blank or `N/AVAIL`), so keep geography logic null-aware.

## AI Interpretation Rules
1. If a user asks for portfolio premium, renewal premium, or policy lifecycle activity, this table is the correct source.
2. Always state which date field is being used for time-based analysis in the final answer because `transactionDate`, `termEffectiveDate`, and `episodeEffectiveDate` answer different business questions.
3. If a user asks for policy count, default to `count(distinct policyNumber)` unless they explicitly ask for transaction count.
4. Do not compute cancellation rate by simply dividing cancellation rows by all rows. Cancellation questions require policy-aware logic and a clearly defined denominator.
5. If results depend on the latest known policy state, deduplicate to one row per policy using the latest `transactionDatetime` unless the business question is explicitly transaction-based.

## AI Query Guidance
1. Use `sum(writtenPremiumAmount)` for premium-related questions, but choose the time field intentionally and explain that choice.
2. For earned-like business interpretations of new or renewal sales timing, `termEffectiveDate` is usually the most business-aligned default because it reflects when the policy term takes effect.
3. Use `transactionDate` or `transactionDatetime` when the question is about when the transaction was processed or completed in the source system.
4. Use `episodeEffectiveDate` when the question is about when a specific change became effective within the policy term.
5. Use `riskClassStandardCode` for product subtype questions such as condo, tenant, or motorcycle segmentation.
6. Use `lineOfBusinessStandardCode` for top-level Auto versus Home splits.
7. `postalCode` is stored as uppercase Canadian postal code without a space. FSA can be derived from the first three characters.
8. `policyNumber` is not a primary key. Joining or aggregating at policy level may require a latest-row selection or another dedup rule to avoid double counting.
9. For quote-to-policy analysis, use `insurance_policies.transactionNumber = insurance_quotes.jobNumber` and control duplication on the policy side before aggregation.
10. For active-customer or profile enrichment, join `insurance_policies.policyNumber = insurance_customers.policyNumber` and apply policy-side dedup logic that matches the business question.

## Common Safe Questions
1. Distinct policy count by date range.
2. Written premium trend by effective date, transaction date, or renewal period.
3. New business, renewal, cancellation, and policy change counts by period.
4. Home versus Auto portfolio mix.
5. Risk-class segmentation such as condo, tenant, homeowners, or motorcycle.
6. Geography summaries by province or FSA.

## Out-of-Scope Examples for This Table
1. Pre-Aviva historical policy analysis before the available transaction window.
2. Exact reconstruction of raw source deduplication logic using fields not present in the curated table.
3. Customer-level identity analysis across households or people, because this table is policy-transaction focused.

## Data Dictionary
1. Data types below follow BigQuery type names (`STRING`, `NUMERIC`, `DATE`, `DATETIME`) even when development runtime is PostgreSQL.
2. The explanation column is business-authored semantic guidance for AI interpretation and query construction.

| ordinal_position | column_name | data_type | explanation |
| --- | --- | --- | --- |
| 1 | policyNumber | STRING | Source-system policy identifier. In Guidewire PolicyCenter context, policy numbers commonly begin with `W`. This is the policy identifier, but not the row-level key in this table. Example: `W0012345`. |
| 2 | transactionType | STRING | Standard transaction type description for the policy contract event represented by the row. Typical values include `New Business`, `Policy Change`, `Renewal`, `Cancellation`, and `Reinstatement`. |
| 3 | transactionNumber | STRING | Business identifier for a single policy transaction. A policy transaction is any change to the policy contract. Example: `S001234567`. |
| 4 | lineOfBusinessStandardCode | STRING | Top-level Aviva line of business for the policy. Current valid values in this curated table are `PersonalAuto` and `Homeowners` only. |
| 5 | riskClassStandardCode | STRING | Codified risk class under the line of business. This is the main field for subtype questions such as homeowners, tenants, condo, motorcycle, ATV, trailer, or watercraft. |
| 6 | transactionDatetime | DATETIME | Timestamp when the transaction was completed in the source system. This reflects when the transaction occurred operationally, not necessarily when it became effective within the term. |
| 7 | transactionDate | DATE | Derived date portion of `transactionDatetime`. Use when the question is date-grain operational transaction activity. |
| 8 | termEffectiveDate | DATE | Start date of the policy term to which the transaction applies. This is usually the most business-aligned date for policy start and premium timing analysis. |
| 9 | termExpiryDate | DATE | End date of the policy term to which the transaction applies. This is generally the policy expiry date. Aviva policies are usually annual policies. |
| 10 | episodeEffectiveDate | DATE | Date when a specific policy change takes effect within the policy term. |
| 11 | writtenPremiumAmount | NUMERIC | Transaction-level written premium amount for the coverage item at the time the transaction became valid. This is the main premium measure in the table, but time alignment must be chosen carefully. Example: `750.35`. |
| 12 | province | STRING | Two-character Canadian province abbreviation for the insured risk location. For Auto this maps to garaging province; for Home it maps to property risk province. |
| 13 | postalCode | STRING | Six-character Canadian postal code for the insured risk location, stored without a space and in uppercase, for example `M5G1L7`. |
| 14 | loyaltyDate | DATE | First-known policy creation date, also known as the first-ever policy term start date. Useful for tenure-style analysis. |

## Lookup Values
This section lists the categorical mappings that are most important for interpretation and query quality. It is expanded here because `riskClassStandardCode` is often needed to translate user wording into SQL filters.

| field_name | value | meaning | query note |
| --- | --- | --- | --- |
| transactionType | New Business | Newly bound policy term | Use for new-business transaction counts or premium segmentation |
| transactionType | Policy Change | Mid-term change to an existing policy | Do not treat as new policy creation |
| transactionType | Renewal | Policy renewed into another term | Same `policyNumber` can continue across terms |
| transactionType | Cancellation | Policy cancelled before term expiry | Requires careful denominator logic in rate calculations |
| transactionType | Reinstatement | Policy reinstated after prior cancellation action | Consider lifecycle sequencing when analyzing cancellations |
| lineOfBusinessStandardCode | PersonalAuto | Personal auto line of business | Use for Auto portfolio segmentation |
| lineOfBusinessStandardCode | Homeowners | Home line of business family in current curated output | Use for Home portfolio segmentation |
| riskClassStandardCode | homeowners | Owner-occupied home policy risk class | Use for standard homeowner policy questions |
| riskClassStandardCode | tenants | Tenant or renter policy risk class | Use for renter or tenant policy questions |
| riskClassStandardCode | condo | Condominium unit policy risk class | Use for condo policy questions |
| riskClassStandardCode | travel_trailer | Travel trailer risk class | Treat as recreational trailer or trailer-type property coverage within Homeowners line |
| riskClassStandardCode | fishing_boat | Fishing boat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | runabout | Runabout boat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | personal_watercraft | Personal watercraft risk class such as Jet Ski style vehicles | Watercraft subtype within Homeowners line |
| riskClassStandardCode | cruiser | Cruiser boat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | pontoon_boat | Pontoon boat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | sailboat | Sailboat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | bass_boat | Bass boat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | jet_boat | Jet boat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | deckboat | Deck boat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | ski_boat | Ski boat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | sport_boat | Sport boat risk class | Watercraft subtype within Homeowners line |
| riskClassStandardCode | canone_kayak_other | Canoe, kayak, or other small-watercraft risk class | Watercraft/specialty subtype within Homeowners line |
| riskClassStandardCode | N/AVAIL | Classification not available from source mapping | Keep null-aware and unknown-aware logic in subtype analysis |
| riskClassStandardCode | private_passenger | Standard private passenger vehicle risk class | Default Auto subtype for ordinary passenger vehicles |
| riskClassStandardCode | all_terrain_vehicle | All-terrain vehicle risk class | Use for ATV policy questions |
| riskClassStandardCode | motorcycle | Motorcycle risk class | Use for motorcycle policy questions |
| riskClassStandardCode | snowmobile | Snowmobile risk class | Use for snowmobile policy questions |
| riskClassStandardCode | passenger_trailer | Passenger trailer risk class | Auto-adjacent trailer subtype |
| riskClassStandardCode | motorhome | Motorhome or RV-style risk class | Use for motorhome policy questions |
| riskClassStandardCode | null | Missing risk class value | Keep null-aware logic when grouping or filtering |

## Grain and Keys
1. Grain: one row per policy transaction record as provided in the curated source file.
2. `policyNumber` is not the primary key because multiple transactions can exist for the same policy.
3. `transactionNumber` identifies a transaction, but downstream logic should still validate whether one row per transaction is sufficient for the specific analysis.
4. When joining policy-level summaries to other datasets, deduplicate intentionally to avoid Cartesian inflation.
5. In the current loaded snapshot, `transactionNumber` is not unique and must not be treated as a primary key.

## Change Log
1. 2026-08-08 | Initial table-specific scope and premium interpretation rules | PDS - PCI Analytics Team
2. 2026-08-08 | Reorganized for AI ingestion, removed repeated content, and normalized dictionary and lookup structure | PDS - PCI Analytics Team
3. 2026-08-08 | Expanded line-of-business and subtype lookup guidance and clarified date-field disclosure in AI answers | PDS - PCI Analytics Team
4. 2026-08-09 | Harmonized three-table join guidance and added null-aware geography and key-cardinality cautions | PDS - PCI Analytics Team