# AI SQL Agent State Machine Cheat Sheet

Companion runbook: [AI SQL Agent Runtime Ops](AI_SQL_AGENT_RUNTIME_OPS.md)

## Purpose
A compact state machine for an English-to-SQL AI agent that asks clarifying questions when needed, validates SQL before execution, and handles runtime failures with bounded retries.

## Diagram

```mermaid
stateDiagram-v2
    [*] --> Intake
    Intake --> SlotCheck

    SlotCheck --> Clarify : missing required info
    Clarify --> SlotCheck : user replied

    SlotCheck --> SourceMap : enough info
    SourceMap --> Feasibility

    Feasibility --> RespondCannot : not answerable
    Feasibility --> SQLDraft : answerable

    SQLDraft --> SQLEval
    SQLEval --> Execute : pass
    SQLEval --> SQLDraft : fail + eval retries left
    SQLEval --> RespondFail : fail + eval retries exhausted

    Execute --> RespondSuccess : success
    Execute --> ErrorClassify : failure

    ErrorClassify --> SQLDraft : retryable + exec retries left
    ErrorClassify --> RespondFail : non-retryable or retries exhausted

    RespondCannot --> [*]
    RespondSuccess --> [*]
    RespondFail --> [*]
```

## State Table

1. Intake
- Enter: New user question
- Do: Parse intent draft
- Exit: SlotCheck

2. SlotCheck
- Enter: After Intake or Clarify
- Do: Verify required slots (metric, time range, filters, granularity)
- Exit: Clarify if critical slots missing; SourceMap if enough info

3. Clarify
- Enter: Missing critical slots
- Do: Ask one focused question
- Exit: SlotCheck
- Limit: max 2 clarification turns

4. SourceMap
- Enter: Enough info captured
- Do: Map question to approved data source/view
- Exit: Feasibility

5. Feasibility
- Enter: Source mapped
- Do: Decide if source can answer
- Exit: RespondCannot if not answerable; SQLDraft if answerable

6. SQLDraft
- Enter: Feasible question or retry
- Do: Produce read-only SQL using allowed objects
- Exit: SQLEval

7. SQLEval
- Enter: SQL drafted
- Do: Validate safety, correctness, and cost guardrails
- Exit: Execute if pass; SQLDraft if fail and retries remain; RespondFail if retries exhausted
- Limit: max 3 eval cycles total

8. Execute
- Enter: SQLEval pass
- Do: Run SQL via MCP tool
- Exit: RespondSuccess if success; ErrorClassify if failure

9. ErrorClassify
- Enter: Execution failure
- Do: Normalize error type (syntax, missing column, missing table, permission, timeout, quota)
- Exit: SQLDraft if retryable and retries remain; RespondFail otherwise
- Limit: max 2 execution retries

10. RespondSuccess
- Enter: SQL succeeded
- Do: Return result plus assumptions (time window and filters)
- Exit: End

11. RespondCannot
- Enter: Not answerable from current source
- Do: Explain missing data and suggest closest answerable question
- Exit: End

12. RespondFail
- Enter: Retries exhausted or non-retryable failure
- Do: Return concise failure reason and next step
- Exit: End

## Guardrails

1. Read-only SQL only (`SELECT` and safe CTEs).
2. Enforce hard retry caps.
3. Stop and respond once a cap is reached.
4. Log transitions and error classes for tuning.
5. Start with one evaluator; add more only when metrics justify it.

## Evaluator Output Schema (Recommended)

```json
{
  "verdict": "pass|fail",
  "errors": ["blocking issue 1"],
  "warnings": ["non-blocking note"],
  "fix_instructions": ["specific change for generator"],
  "risk_level": "low|medium|high",
  "estimated_cost_tier": "low|medium|high"
}
```

## Default Limits

1. Clarification turns: 2
2. SQL draft/evaluate cycles: 3
3. Execution retries: 2
4. Total tool-call budget per request: 6 to 8
