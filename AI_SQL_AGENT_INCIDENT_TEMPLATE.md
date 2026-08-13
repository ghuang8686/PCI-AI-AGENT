# AI SQL Agent Incident Template

## Purpose
Use this template to capture incidents consistently and speed up diagnosis, mitigation, and prevention.

## Incident Header
- Incident ID:
- Date and time opened:
- Reporter:
- Owner:
- Severity: Sev1 | Sev2 | Sev3
- Status: Open | Mitigated | Resolved | Closed

## Impact Summary
- User impact:
- Start time:
- End time:
- Duration:
- Affected requests (% or count):
- Affected user groups:

## Symptom Pattern
- Primary symptom: permission failures | timeouts | evaluator failures | cannot-answer spike | other
- First alert source:
- Latest observed behavior:

## Metrics Snapshot
- Success rate:
- Cannot-answer rate:
- Failed-after-retries rate:
- Median latency:
- P95 latency:
- Top error categories:

## Scope and Blast Radius
- Affected environments: dev | staging | prod
- Affected datasets/views:
- Affected tools or integrations:
- Regions/tenants impacted:

## Timeline
- T0 Detection:
- T+ Mitigation step 1:
- T+ Mitigation step 2:
- T+ Recovery confirmed:
- T+ Full resolution:

## Triage Checklist
1. Confirm service account IAM for required datasets and views.
2. Confirm source tables and view schema did not change unexpectedly.
3. Confirm partition filter and scan bounds are present in generated SQL.
4. Confirm retry caps and stop conditions are functioning.
5. Confirm evaluator outputs include actionable fix instructions.
6. Confirm MCP execution path is healthy and returning normalized errors.

## Error-Specific Deep Checks

### Permission Failures
- Missing role or dataset binding:
- Recent IAM changes:
- Temporary workaround used:
- Permanent fix:

### Timeout or Quota Failures
- Query scan size estimate:
- Partition pruning status:
- LIMIT or narrowed time window applied:
- Workload or concurrency spikes observed:

### Repeated SQLEval Failures
- Common evaluator blocking reason:
- Generator prompt drift or regression:
- Schema dictionary freshness:
- Example failing query fingerprint:

### Cannot-Answer Spikes
- Missing semantic mappings:
- Missing source fields:
- Clarification prompt quality issues:
- Candidate source/modeling changes:

## Immediate Mitigation
- Mitigation action taken:
- Change owner:
- Time applied:
- User communication sent:

## Root Cause Analysis
- Primary root cause:
- Contributing factors:
- Why existing guardrails missed it:

## Corrective and Preventive Actions
- Action 1:
  - Owner:
  - Due date:
  - Success metric:
- Action 2:
  - Owner:
  - Due date:
  - Success metric:
- Action 3:
  - Owner:
  - Due date:
  - Success metric:

## Verification and Closeout
- Verification query/tests executed:
- Post-fix metric comparison window:
- Residual risk:
- Close date:
- Approved by:

## Evidence Links
- Dashboard links:
- Log/query IDs:
- Related PRs:
- Related runbooks:
