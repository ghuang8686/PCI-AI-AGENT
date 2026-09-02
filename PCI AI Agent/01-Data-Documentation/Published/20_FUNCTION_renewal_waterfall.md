# Function: fn_renewal_waterfall

## Purpose
Returns Renewal Waterfall metrics for a user-selected date window, with optional filters for line of business and marketing plan.

## Fully qualified name
pci-prod-pds.PCI_AI_AGENT.fn_renewal_waterfall(
	p_start_date DATE,
	p_end_date DATE,
	p_line_of_business_codes ARRAY<STRING>,
	p_marketing_plans ARRAY<STRING>
)

## When to use
Use this function when the user asks about Renewal Waterfall metrics, including:
- start_gwp_new
- new_business
- policy_change
- reinstatement
- renewals
- cancellations_flat
- cancellations_midterm
- expired_gwp
- end_gwp_add_wf

Do not rebuild this logic from raw tables in ad-hoc SQL unless explicitly requested.

## Business rules from Tableau
Start GWP:
- Transactions before start date: transaction date < start date and episode effective date < start date.
- Active policies at start date: term effective date < start date and term expiry date >= start date.
- Not cancelled at start date: latest policy transaction as of start date per policy number is not a cancellation.

Waterfall components:
- new_business, policy_change, reinstatement, renewals, cancellations are aggregated using transactionType.
- cancellations_flat: cancellation happens at term start date (policy cancelled before it effectively starts).
- cancellations_midterm: cancellation happens after term start date and during term.

Expired GWP:
- Policy is included in Start GWP and expires during the selected date window.

End GWP:
- end_gwp_add_wf = start_gwp_new + new_business + policy_change + reinstatement + renewals + cancellations_flat + cancellations_midterm + expired_gwp

## Parameters
| Parameter | Type | Meaning | Guidance |
|---|---|---|---|
| p_start_date | DATE | Inclusive start date for the requested period. | Required. |
| p_end_date | DATE | Inclusive end date for the requested period. | Required for function execution, even when the user asks only for start_gwp_new. |
| p_line_of_business_codes | ARRAY<STRING> | Filter by line of business standard code. | Use NULL for all lines of business. Supported values: PersonalAuto, Homeowners. |
| p_marketing_plans | ARRAY<STRING> | Filter by marketing plan for new business context. | Use NULL for all plans. Supported values include affinity, group, retail. |

### NULL handling notes
- Parameter value NULL means no filter on that dimension.
- Array value [NULL] means match records where the target column value is NULL.

## Output grain
Single-row summary for the selected time window and filter set.

## Output columns
| Column | Type | Definition | Business notes |
|---|---|---|---|
| start_gwp_new | NUMERIC | Starting GWP at p_start_date under waterfall eligibility rules. | Depends on p_start_date only in business logic, but function still requires p_end_date parameter. |
| new_business | NUMERIC | GWP impact from New Business transactions during the selected window. | Uses transactionType mapping from source logic. |
| policy_change | NUMERIC | GWP impact from Policy Change transactions during the selected window. | Net movement component in waterfall. |
| reinstatement | NUMERIC | GWP impact from Reinstatement transactions during the selected window. | Positive movement when policy coverage resumes. |
| renewals | NUMERIC | GWP impact from Renewal transactions during the selected window. | Renewal movement component. |
| cancellations_flat | NUMERIC | GWP impact from flat cancellations in the selected window. | Cancellation at term start. |
| cancellations_midterm | NUMERIC | GWP impact from midterm cancellations in the selected window. | Cancellation during term after start. |
| expired_gwp | NUMERIC | GWP for policies that were in Start GWP and expired during the window. | Treated as waterfall expiry movement. |
| end_gwp_add_wf | NUMERIC | Ending GWP after waterfall components are applied. | Composite result under dashboard definition. |

## SQL examples
All metrics for a date range:
SELECT
	start_gwp_new,
	new_business,
	policy_change,
	reinstatement,
	renewals,
	cancellations_flat,
	cancellations_midterm,
	expired_gwp,
	end_gwp_add_wf
FROM pci-prod-pds.PCI_AI_AGENT.fn_renewal_waterfall(
	DATE '2026-01-01',
	DATE '2026-05-30',
	NULL,
	NULL
);

All metrics for Auto policy only:
SELECT
	start_gwp_new,
	new_business,
	policy_change,
	reinstatement,
	renewals,
	cancellations_flat,
	cancellations_midterm,
	expired_gwp,
	end_gwp_add_wf
FROM pci-prod-pds.PCI_AI_AGENT.fn_renewal_waterfall(
	DATE '2026-01-01',
	DATE '2026-05-30',
	['PersonalAuto'],
	NULL
);

All metrics for selected marketing plans:
SELECT
	start_gwp_new,
	new_business,
	policy_change,
	reinstatement,
	renewals,
	cancellations_flat,
	cancellations_midterm,
	expired_gwp,
	end_gwp_add_wf
FROM pci-prod-pds.PCI_AI_AGENT.fn_renewal_waterfall(
	DATE '2026-01-01',
	DATE '2026-05-30',
	NULL,
	['affinity', 'group']
);

If user asks only for start_gwp_new:
- Still provide p_end_date because the function requires it.
- Recommended default: DATE_ADD(p_start_date, INTERVAL 1 DAY), unless the user provides a specific end date.

## Query behavior guidance
- If user requests specific metrics, select only the requested output columns.
- This function usually returns a single-row summary and does not require joins to other assets.