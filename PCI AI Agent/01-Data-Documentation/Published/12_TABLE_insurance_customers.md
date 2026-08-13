# 12_TABLE_insurance_customers
Table name: insurance_customers
Source table update frequency: Weekly

## Metadata
1. Owner: PDS - PCI Analytics Team
2. Version: v1.2
3. Last reviewed date: 2026-08-09
4. Status: Published

## Background
1. This is a curated business table for active-policy customer profiles provided by Aviva.
2. Although the table is named as customers, the grain is policy-level active records.
3. PII fields are removed or hashed before publication.
4. This table is refreshed weekly, so point-in-time results represent the latest weekly snapshot rather than real-time status.

## Table Purpose
1. This table stores active-policy customer profile attributes at policy grain.
2. It supports active-policy counts, active-customer counts, and demographic segmentation.

## Scope Rules
1. `insurance_customers` includes active/effective policies at source snapshot time only.
2. Expired or cancelled policies are generally excluded from this table.
3. This table does not contain premium measures.
4. Individual PII is not directly available. Phone and email are hashed.
5. Customer geography is Canada.
6. Aviva does not market in Quebec, but rare QC records can appear as data outliers.
7. Because refresh is weekly, a small timing lag may exist for very recent status changes.

## AI Interpretation Rules
1. If the user asks for active policy count, use `count(distinct policyNumber)`.
2. If the user asks for active customer count, default to `count(distinct accountNumber)` and explicitly state that `accountNumber` is the counting key.
3. `termEffectiveDate` is policy start date and `termExpiryDate` is policy end date.
4. `hashedPhoneNumber` and `hashedEmail` may be used for distinct hashed-contact style analysis, but never treated as recoverable PII.
5. For cross-table analysis with `insurance_policies`, join on `policyNumber` and control duplication on the policy-transaction side before aggregating.

## AI Query Guidance
1. Use `policyType` for Homeowners versus PersonalAuto segmentation in active business views.
2. Use `provinceStandardCode`, `postalCode`, and normalized `cityName` for geography analysis.
3. For city-level analysis, normalize case (for example `lower(cityName)`) because input formatting is user-entered and inconsistent.
4. For demographic distributions, include null-awareness notes for `genderCode`, `maritalStatusCode`, and `age`.
5. For active-customer proxies, prefer `accountNumber` first; use hashed contact fields only when explicitly requested.
6. Do not answer premium questions from this table; route those to `insurance_policies` or `insurance_quotes` depending on intent.
7. There is no direct documented join from `insurance_customers` to `insurance_quotes`; bridge through `insurance_policies` when a combined question requires both.

## Common Safe Questions
1. Active policy count by policy type.
2. Active customer count by province.
3. Gender or marital-status distribution of active customers with null-rate disclosure.
4. Active portfolio split between Homeowners and PersonalAuto.
5. Distinct active customers by FSA or city.

## Out-of-Scope Examples for This Table
1. Premium amount, written premium, or renewal premium analysis.
2. Full policy lifecycle trend analysis over all transaction events.
3. Direct PII retrieval such as real email, real phone, or exact customer identity.
4. Real-time in-force status as of current minute.

## Data Dictionary
1. Data types below follow BigQuery type names (`STRING`, `FLOAT64`, `DATE`) even when development runtime is PostgreSQL.
2. The explanation column is business-authored semantic guidance for AI interpretation and query construction.

| ordinal_position | column_name | data_type | explanation |
| --- | --- | --- | --- |
| 1 | policyNumber | STRING | Source-system policy identifier. In the current snapshot this is unique per row and represents one active policy record. |
| 2 | genderCode | STRING | Gender value of policy holder. Current observed values are `Male`, `Female`, `X`, and null. Null share is material and should be disclosed in distribution results. |
| 3 | age | FLOAT64 | Age of policy holder. Contains nulls and possible outliers; use null-aware summaries when reporting age distributions. |
| 4 | maritalStatusCode | STRING | Marital status value. Typical values include `Married`, `Single`, `Common Law`, `Unknown`, `Divorced`, `Separated`, `Widowed`, and null. |
| 5 | preferredLanguageCode | STRING | Preferred language. Current observed values are `English` and `French`, with English as dominant. |
| 6 | cityName | STRING | Customer city name. Input is not standardized and may vary by casing or formatting. Consider normalization for grouping. |
| 7 | postalCode | STRING | Customer postal code in uppercase without space (for example `T3E3S6`). |
| 8 | provinceStandardCode | STRING | Two-character Canadian province or territory code (for example `ON`, `AB`, `NS`). |
| 9 | termEffectiveDate | DATE | Policy effective start date. |
| 10 | termExpiryDate | DATE | Policy expiry end date. |
| 11 | hashedPhoneNumber | STRING | Hashed phone identifier. Useful for distinct-hash analytics only; not reversible customer PII. |
| 12 | hashedEmail | STRING | Hashed email identifier. Useful for distinct-hash analytics only; not reversible customer PII. |
| 13 | accountNumber | STRING | Customer account-level identifier. Not unique per row because one account can hold multiple policies; often closer to household than individual person. |
| 14 | policyType | STRING | Active policy line value. Current observed values are `Homeowners` and `PersonalAuto`. |

## Lookup Values
This section lists targeted categorical mappings that are most important for interpretation and query quality.

| field_name | value | meaning | query note |
| --- | --- | --- | --- |
| policyType | Homeowners | Homeowners active policy | Use for Home active portfolio segmentation |
| policyType | PersonalAuto | Personal auto active policy | Use for Auto active portfolio segmentation |
| preferredLanguageCode | English | Preferred language English | Dominant value in current data |
| preferredLanguageCode | French | Preferred language French | Minority segment; include when language splits are requested |
| genderCode | Male | Declared male | Include null-rate caveat in gender analysis |
| genderCode | Female | Declared female | Include null-rate caveat in gender analysis |
| genderCode | X | Non-binary or alternative marker from source | Low-frequency class; keep as separate bucket |
| genderCode | null | Missing gender value | Keep null bucket visible in demographic summaries |
| maritalStatusCode | Married | Married status | Highest-frequency marital class in current data |
| maritalStatusCode | Single | Single status | Standard marital class |
| maritalStatusCode | Common Law | Common-law status | Keep as separate category |
| maritalStatusCode | Unknown | Source-labeled unknown | Do not merge silently into null |
| maritalStatusCode | Divorced | Divorced status | Standard marital class |
| maritalStatusCode | Separated | Separated status | Standard marital class |
| maritalStatusCode | Widowed | Widowed status | Standard marital class |
| maritalStatusCode | null | Missing marital status value | Keep null bucket visible in demographic summaries |

## Grain and Keys
1. Grain: one row per active policy record in the current weekly snapshot.
2. In the current load, `policyNumber` is unique at row level.
3. `accountNumber` can map to multiple policies and is better interpreted as account or household level.
4. For joins to `insurance_policies`, use `policyNumber`, then deduplicate the policy-transaction side to the intended grain before aggregation.
5. If a use case also needs quotes, join through policies (`customers.policyNumber -> policies.policyNumber -> policies.transactionNumber = quotes.jobNumber`) and keep explicit grain control at each step.

## Change Log
1. 2026-08-08 | Initial customer table draft | PDS - PCI Analytics Team
2. 2026-08-09 | Reorganized for AI ingestion, removed repeated content, and added join-safe guidance and normalized dictionary/lookup sections | PDS - PCI Analytics Team
3. 2026-08-09 | Added QC outlier note and confirmed accountNumber as default active-customer key | PDS - PCI Analytics Team
4. 2026-08-09 | Harmonized three-table join-path guidance and clarified customers-to-quotes bridge rule | PDS - PCI Analytics Team