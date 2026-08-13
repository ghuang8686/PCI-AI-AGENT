# AI SQL Agent Runtime Ops

Companion incident template: [AI SQL Agent Incident Template](AI_SQL_AGENT_INCIDENT_TEMPLATE.md)

## Purpose
Fast runbook for day-to-day operation of the AI SQL agent in production.

## Happy Path
1. Parse question and extract intent.
2. Check required slots: metric, time range, filters, granularity.
3. Ask clarification if a critical slot is missing.
4. Map to allowed source.
5. Confirm answerability.
6. Draft read-only SQL.
7. Evaluate SQL.
8. Execute SQL.
9. Return result with assumptions.

## Retry Policy
1. Clarification turns: max 2.
2. SQL draft and evaluate cycles: max 3.
3. Execution retries: max 2.
4. Total tool-call budget per request: max 8.

## Stop Conditions
1. Required information still missing after clarification limit.
2. SQL evaluation keeps failing after limit.
3. Execution error is non-retryable.
4. Execution retries exhausted.

## Error Classification
1. syntax
2. missing_column
3. missing_table
4. permission
5. timeout
6. quota

## Retryability Matrix
1. syntax: retryable
2. missing_column: retryable
3. missing_table: retryable
4. permission: non-retryable unless IAM recently changed
5. timeout: retryable with narrower scope
6. quota: retryable with smaller query or delayed retry

## Evaluator Gate
Pass only if all checks are true:
1. Read-only SQL only.
2. Allowed datasets and views only.
3. Bounded query (time filter and limit as policy requires).
4. Aggregation and join logic are consistent.

## User-Facing Responses
1. Success
- Return answer, row count, and assumptions used.

2. Cannot answer from source
- Explain the missing field or source.
- Suggest the closest answerable question.

3. Failed after retries
- Give concise error category and one next step.

## Observability
Log per request:
1. state transitions
2. clarification count
3. evaluator failures
4. execution failures by category
5. total latency
6. final status: success, cannot_answer, failed

## On-Call Quick Checks
1. Permission errors spike
- Verify service account IAM on dataset and views.

2. Timeout spike
- Check partition filters and scan volume.

3. Syntax errors spike
- Review SQL generator prompt and evaluator feedback quality.

4. Cannot-answer spike
- Expand semantic layer or improve clarification prompts.
