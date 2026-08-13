# 10_TABLE_insurance_quotes
Table name: insurance_quotes
Source table update frequency: Daily

## Metadata
1. Owner: PDS - PCI Analytics Team
2. Version: v1.4
3. Last reviewed date: 2026-08-09
4. Status: Published

## Background
1. This is a curated business table used for PCI quote tracking and Excel dashboard reporting.
2. Data is provided by carrier Aviva.
3. The table captures quote-flow records and quote-stage sales signals (bound quotes), not full policy lifecycle.
4. Some fields are derived to support reporting and pivot analysis.

## Table Purpose
1. This table stores PCI quote-flow data for new business quote lifecycle analysis.
2. It supports quote, lead, sale (bound quote), and quote-stage premium analytics.

## Scope Rules
1. `insurance_quotes` includes quote-flow records only.
2. Bound premium in this table represents premium from bound quotes only.
3. Renewals are not included in this table.
4. Post-bind policy updates are not included in this table.
5. This table must not be used as total portfolio premium.
6. Customer geography is Canada.

## AI Interpretation Rules
1. If a user asks for total premium including renewals, do not answer with `insurance_quotes` bound premium as total premium.
2. Explain the scope limitation clearly and state that renewals and post-bind policy lifecycle events are not present in this table.
3. When the user is asking about portfolio premium, renewals, cancellations, or policy lifecycle activity after bind, route the question to `insurance_policies` instead of forcing an answer from `insurance_quotes`.
4. Offer a nearest answerable alternative from this table only when the user intent is still quote-stage, such as bound quote premium for a specific time range.

## AI Query Guidance
1. For quote creation trend questions, prefer `originalQuoteCreateDate` and related derived fields.
2. For quote update or sold timing questions, prefer `quoteUpdateDatetime` and related sold-date derived fields.
3. For conversion metrics, use `sum(totalSale) / sum(totalLead)`.
4. To remove known bot-email noise, filter `botEmailIndicator = 'No'` when requested.
5. Treat `jobNumber` as the quote identifier in this curated table.
6. Use `soldGWP` for bound quote premium context only, not portfolio premium.
7. For cross-table analysis, use `insurance_quotes.jobNumber = insurance_policies.transactionNumber` as the business join path.
8. Join cautiously because `insurance_policies.transactionNumber` is not guaranteed to be a primary key in the curated model.
9. To avoid Cartesian inflation, pre-deduplicate the policy side before joining, or aggregate each side to the intended grain first.
10. For customer-level outputs (for example active-customer segmentation), route through `insurance_policies` and then join to `insurance_customers` by `policyNumber` with explicit grain control.

## Common Safe Questions
1. Daily quote count by date range.
2. Quote-to-sale conversion based on quote-flow records.
3. Bound quote premium trends by period.
4. Top FSA by quote count.

## Out-of-Scope Examples for This Table
1. Total portfolio premium including renewals.
2. Policy premium updates after bind.
3. Renewal premium trends.
4. Quote-to-policy analysis that ignores duplicate-control logic on the policy side.

## Data Dictionary
1. Data types below follow BigQuery type names (`STRING`, `INT64`, `NUMERIC`, `DATE`, `DATETIME`) even when development runtime is PostgreSQL.
2. The explanation column is business-authored and should be treated as semantic guidance for question understanding.

| ordinal_position | column_name | data_type | explanation |
| --- | --- | --- | --- |
| 1 | fileSource | STRING | Quote source. Typical values: `Contact Center`, `Digital`. If a quote appears in both sources, this field is set to `Contact Center`. Should not be null in curated output. |
| 2 | week | INT64 | Derived from `originalQuoteCreateDate` using Excel-style week logic. BigQuery derivation: `EXTRACT(WEEK FROM DATE(originalQuoteCreateDate)) + 1`. Use for business week reporting aligned with Excel. |
| 3 | campaignCode | STRING | Source of online quotes (for example SEO, SEM, Meta ads, PCI marketing). Quotes that start in call center should typically have null value. |
| 4 | jobNumber | STRING | Quote ID. Treated as primary key in this curated table. |
| 5 | productCode | STRING | Quote product type. Typical values: `Homeowners`, `PersonalAuto`. |
| 6 | marketingPlan | STRING | Marketing plan code. Typical values: `retail`, `affinity`, `group`, null. `retail` is non-PCO customers; `affinity` is PCO customers; `group` is employees. Null exists but is rare. |
| 7 | status | STRING | Status from call center quote if present, otherwise from digital quote. Digital is typically `Quoted` because only completed digital quotes are provided. Call center definitions: `Quoted` = premium generated; `Bound` = policy sold; `Refused` = quote not taken; `Withdrawn` = quote withdrawn by agent; `Declined` = quote declined by carrier. |
| 8 | quoteSourceSystem | STRING | Source system of quote. `giwebportalportal` indicates web-originated quote. `policycenter` indicates phone-originated quote. |
| 9 | totalCostReport | NUMERIC | Premium of quote including tax. |
| 10 | city | STRING | Customer city. Free-form values; formatting is not standardized. |
| 11 | province | STRING | Two-character province or territory abbreviation. Includes Canadian provinces or territories and a small number of null values. |
| 12 | postalCode | STRING | Customer postal code, uppercase with a space after first three characters (for example `M5G 1L7`). |
| 13 | combinedPolicyIndicator | STRING | Combined-policy flag for quote. `1` indicates combined policy; otherwise it is monoline. Usually available only when quote exists in call center source; digital-only quotes often have null. |
| 14 | periodStartDatetime | DATETIME | Policy effective datetime. Use date extraction when user asks date-level questions. |
| 15 | jobCreateDatetime | DATETIME | Quote creation time in EST. Only available in call center data. For general quote creation questions, prefer `originalQuoteCreateDate` or fallback to `quoteUpdateDatetime` when needed. |
| 16 | quoteUpdateDatetime | DATETIME | Latest quote update time in EST. Combined field across call center (`jobUpdateDatetime`) and digital (`quoteUpdateDatetime`) source logic. |
| 17 | Producercodedescription | STRING | Producer code description, mainly call-center context. Typical values: `PCI Online`, `PCI Agency`. Combined with `quoteSourceSystem`, it indicates quote trajectory: `giwebportalportal -> PCI Online` (digital only), `giwebportalportal -> PCI Agency` (start online then call), `policycenter -> PCI Agency` (call only), `policycenter -> PCI Online` (rare). |
| 18 | duplicateCheck | STRING | Dedup status with values `Duplicate` or `Unique`. `Unique` means quote is in one source only; `Duplicate` means quote is in both sources. |
| 19 | quotedOnlineThenCallCenter | STRING | Binary (`Yes`, `No`). `Yes` indicates `quoteSourceSystem = giwebportalportal` and quote appears in both sources. |
| 20 | duplicateFileSource | STRING | Dedup helper column. Typical values: `Contact Center`, `no`. `no` means quote is in one source only; `Contact Center` means quote appears in both sources and contact-center record is retained. |
| 21 | totalLead | INT64 | Constant value `1`. Used to count quote volume (leads). |
| 22 | totalSale | INT64 | Binary (`0`, `1`) derived from `status`. `1` when `status = Bound`, otherwise `0`. Used in conversion calculation: `sum(totalSale) / sum(totalLead)`. |
| 23 | soldGWP | NUMERIC | Derived from `totalCostReport`. Bound quotes have value; unbound quotes are `0`. Can represent bound quote premium, but only for new business quote-flow context. |
| 24 | originalQuoteCreateDate | DATE | Derived as earliest available quote update datetime across source fields. This date is earlier than or equal to `quoteUpdateDatetime`. |
| 25 | weekQuoteCreated | INT64 | Derived from `originalQuoteCreateDate` using same week logic as `week`. |
| 26 | monthQuoteCreated | INT64 | Derived month from `originalQuoteCreateDate`. |
| 27 | yearQuoteCreated | INT64 | Derived year from `originalQuoteCreateDate`. |
| 28 | FSA | STRING | Derived from first three characters of `postalCode`. |
| 29 | weekLeadSold | INT64 | Derived week from `quoteUpdateDatetime` using same week logic as `week`. |
| 30 | monthLeadSold | INT64 | Derived month from `quoteUpdateDatetime`. |
| 31 | yearLeadSold | INT64 | Derived year from `quoteUpdateDatetime`. |
| 32 | policyEffectiveMonth | INT64 | Derived month from `periodStartDatetime`. |
| 33 | botEmailIndicator | STRING | Bot/test email flag used to reduce test-data pollution. Binary values: `Yes`, `No`. Current rule derives `Yes` for known test addresses such as `johndoe@gmail.com`, typo variants, else `No`. |

## Lookup Values
This section lists targeted categorical mappings that are most important for interpretation and query quality. It is intentionally focused and not exhaustive.

| field_name | value | meaning | query note |
| --- | --- | --- | --- |
| fileSource | Contact Center | Quote record sourced from call-center system or retained as call-center record during dedup | If a quote appears in both sources, this value is set to Contact Center in curated output |
| fileSource | Digital | Quote record sourced from digital/web flow | Use for digital-only segmentation |
| status | Quoted | Premium generated in quote; not sold yet | For digital records, this is often the default status in provided completed quote data |
| status | Bound | Policy sold from quote | Use for sale counting (`totalSale = 1`) |
| status | Refused | Quote not taken by customer | Not sold |
| status | Withdrawn | Quote withdrawn by agent | Not sold |
| status | Declined | Quote declined by carrier underwriting rules | Not sold |
| quoteSourceSystem | giwebportalportal | Quote originated from web | Often used with `Producercodedescription` to infer journey |
| quoteSourceSystem | policycenter | Quote originated from phone/call path | Often indicates call-center initiated quote |
| marketingPlan | retail | Non-PCO customer context | Valid marketing segment |
| marketingPlan | affinity | PCO customer context | Eligible for PCO discount context |
| marketingPlan | group | Employee group context | Additional discount context |
| marketingPlan | null | Missing or outlier value | Keep null-aware logic when segmenting |
| Producercodedescription | PCI Online | Producer context aligned to online handling | With `giwebportalportal`, typically digital-only flow |
| Producercodedescription | PCI Agency | Producer context aligned to agency handling | With `giwebportalportal`, can indicate online then call center assistance |
| duplicateCheck | Unique | Quote appears in one source only | Useful for source-overlap analysis |
| duplicateCheck | Duplicate | Quote appears in both sources | Useful for dedup overlap checks |
| quotedOnlineThenCallCenter | Yes | Quote started online and appears in both sources | Useful for cross-channel trajectory metrics |
| quotedOnlineThenCallCenter | No | Quote does not meet online-then-call condition | Complement set of Yes |
| duplicateFileSource | Contact Center | Duplicate resolved by keeping call-center source record | Dedup lineage indicator |
| duplicateFileSource | no | Quote only exists in one source | Not a duplicate case |
| botEmailIndicator | Yes | Known test/bot email pattern | Exclude when user asks to remove testing pollution |
| botEmailIndicator | No | Not flagged as test/bot pattern | Default for production-like customer rows |

## Grain and Keys
1. Grain: one row per quote-flow record as provided by source file.
2. Key: jobNumber is treated as the quote identifier in this curated table.
3. In the current loaded snapshot, `jobNumber` is unique at row level.
4. For cross-table linkage, `jobNumber` maps to `insurance_policies.transactionNumber`.
5. Because `insurance_policies.transactionNumber` can repeat, perform deduplication or aggregation before joining to prevent row multiplication.

## Change Log
1. 2026-08-06 | Initial table-specific scope and premium interpretation rules | PDS - PCI Analytics Team
2. 2026-08-06 | Refined structure, removed repeated content, and kept placeholders for dictionary and lookups | PDS - PCI Analytics Team
3. 2026-08-07 | Reorganized for AI ingestion, normalized dictionary formatting, and clarified query guidance | PDS - PCI Analytics Team
4. 2026-08-07 | Replaced lookup placeholder with focused categorical mappings and query notes | PDS - PCI Analytics Team
5. 2026-08-08 | Added confirmed quote-to-policy join path and duplicate-safe join guidance | PDS - PCI Analytics Team
6. 2026-08-09 | Harmonized three-table join guidance and documented current key-cardinality observation | PDS - PCI Analytics Team
