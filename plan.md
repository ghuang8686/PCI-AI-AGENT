## Plan: Copilot Studio Topics Implementation

Implement the SQL-agent architecture in Copilot Studio using Topics as the orchestrator and a single backend action for SQL generation/evaluation/execution retries. This keeps the conversation flow controllable, observable, and simpler than multi-sub-agent orchestration for v1.

**Steps**
1. Phase 1 - Define Runtime Contract (blocks all later phases)
2. Specify a single action contract `RunSqlLifecycle` with strict I/O fields: `status`, `answerable`, `result_summary`, `assumptions_used`, `error_type`, `retries_used`, `user_message`, and trace metadata.
3. Define conversation variable schema in Copilot Studio: `metric`, `time_range`, `filters`, `granularity`, `clarification_count`, `eval_retry_count`, `exec_retry_count`, `final_status`, `last_error_type`.
4. Define hard limits and stop conditions in one policy document: clarify <= 2, eval <= 3, exec <= 2, tool budget <= 8.
5. Phase 2 - Build Topic Flow (depends on Phase 1)
6. Create Topic A (`Intake_And_Clarify`) to parse intent and perform single-question clarification loops; increment `clarification_count` per turn and hard-stop on limit.
7. Create Topic B (`Source_Feasibility`) to map question to approved source metadata and branch to `cannot_answer` path when infeasible.
8. Create Topic C (`Sql_Lifecycle`) to call `RunSqlLifecycle` once per request path and consume structured output.
9. Create Topic D (`Failure_Handling`) that branches by `last_error_type` and returns user-safe next-step guidance.
10. Create Global Fallback Topic for unmatched intents/tool exceptions; return short recovery prompt and preserve trace id.
11. Phase 3 - Backend Action Integration (parallel with Phase 2 once contract is stable)
12. Implement/extend backend endpoints for `ParseIntentAndSlots`, `CheckFeasibility`, and `RunSqlLifecycle` (or collapse first two into Topic logic if model quality is sufficient).
13. Add evaluator gate in backend for pre-execution checks: read-only SQL, allowed objects, bounded query, basic join/aggregation sanity.
14. Add execution error normalization in backend to canonical classes: `syntax`, `missing_column`, `missing_table`, `permission`, `timeout`, `quota`, `unknown`.
15. Implement bounded retry loop in backend using request-local counters; never exceed topic-level limits.
16. Phase 4 - Observability and Safety (depends on Phases 2 and 3)
17. Emit structured logs on each transition with counters, error class, and final status.
18. Add dashboard/KPI checks: clarification rate, eval fail rate, first-pass execute success, retry success, unresolved failure rate, p50/p95 latency.
19. Add allowlist/semantic-layer guardrail for approved datasets/views only; reject anything outside policy before execution.
20. Phase 5 - Validation and Rollout (depends on all prior phases)
21. Build a test matrix of 20-30 prompts across success, clarification-needed, infeasible, and execution-failure scenarios.
22. Run dry-run UAT in Copilot Studio test panel with scripted expected outcomes for each branch.
23. Roll out in stages: internal users -> pilot users -> broad users, with rollback trigger thresholds on failure rate and latency.

**Relevant files**
- `/Users/gangh/Documents/MCP_Devlopment/AI_SQL_AGENT_STATE_MACHINE_CHEAT_SHEET.md` - source of states, transitions, retry caps; keep as design baseline.
- `/Users/gangh/Documents/MCP_Devlopment/AI_SQL_AGENT_RUNTIME_OPS.md` - operational guardrails and retryability matrix; align Topic branches to this runbook.
- `/Users/gangh/Documents/MCP_Devlopment/AI_SQL_AGENT_INCIDENT_TEMPLATE.md` - incident response template; map log fields to this template sections.
- `/Users/gangh/Documents/MCP_Devlopment/server.py` - implement/extend tool endpoints, evaluator gate, error normalization, structured logging.
- `/Users/gangh/Documents/MCP_Devlopment/PRODUCTION.md` - add Copilot Studio topic routing and deployment checklist updates.
- `/Users/gangh/Documents/MCP_Devlopment/README.md` - add local testing flow for topic-driven orchestration and troubleshooting.

**Verification**
1. Topic path tests: validate every transition path (success/cannot-answer/fail) from Copilot Studio test panel.
2. Counter tests: verify clarify/eval/exec counters increment and hard-stop exactly at limits.
3. Guardrail tests: ensure write SQL or unapproved objects are rejected before execution.
4. Error normalization tests: inject representative DB errors and confirm canonical `error_type` mapping.
5. End-to-end tests: run 10 realistic business questions and verify consistent assumptions in final responses.
6. Observability checks: confirm logs include transition, counters, error class, trace id, and final status for each request.

**Decisions**
- Include in scope: Topic-based orchestration, single evaluator gate, bounded retries, error-class-based user messaging, structured observability.
- Exclude for v1: multiple sub-agents, per-domain agent sharding, advanced query optimization evaluator.
- Assumption: Copilot Studio can maintain conversation variables and condition branches needed for counters and stops.

**Further Considerations**
1. Should `ParseIntentAndSlots` be a dedicated backend action or LLM-in-topic logic first? Recommendation: backend action for consistency and testability.
2. Should feasibility run via metadata cache or live schema calls? Recommendation: metadata cache for lower latency and deterministic behavior.
3. Should `permission` errors ever auto-retry? Recommendation: no auto-retry unless an explicit policy flag is enabled after IAM updates.
