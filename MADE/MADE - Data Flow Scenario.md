---
tags: [MADE, data-flow, architecture, reference]
created: 2026-08-16
status: active
type: reference
---

# Data Flow — Complete Scenario

> "Should we invest in this startup?" — traced through all 8 steps.

## Where data lives (quick rule)

```
Permanent + queryable?           → PostgreSQL (separate column)
Permanent + just displayed?      → PostgreSQL (JSON column)
Temporary, fast, expires?        → Redis
Find-similar search?             → ChromaDB
Used once and thrown away?       → Don't store anywhere
```

---

## Step 1 — User submits problem

| Data | Where | Why |
|------|-------|-----|
| `trace_id` | PostgreSQL | Permanent key to retrieve the decision |
| `problem` | PostgreSQL | Original question — audit trail |
| `created_at` | PostgreSQL | Always save creation time |
| `status = "processing"` | Redis | Changes frequently — deleted when done |
| HTTP response body | Nowhere | One-time reply to browser |

---

## Step 2 — Orchestrator makes a plan

| Data | Where | Why |
|------|-------|-----|
| `task_plan` | PostgreSQL (JSON) | Audit trail — what was planned |
| LLM prompt | Nowhere | Just an API call — LangSmith captures it |
| Raw LLM response | Nowhere | Only the parsed task_plan matters |
| Task routing map | Redis | Temporary — only needed during execution |

---

## Step 3 — Research Agent runs

| Data | Where | Why |
|------|-------|-----|
| Tavily search queries | Nowhere | Just API parameters |
| Raw web page HTML | Nowhere | Too large — agent processes it |
| Agent scratchpad notes | Redis | Temporary, expires 2 hours |
| Agent output (clean report) | PostgreSQL | Permanent — agent_results table |
| `confidence` | PostgreSQL (Float column) | Queried in voting |
| `sources` | PostgreSQL (JSON) | Displayed — not queried |
| "agent_started" event | Redis Pub/Sub | Streamed to browser live |

---

## Step 4 — All 5 agents complete

5 rows inserted into `agent_results`, all with same `decision_id`.
- `agent_type`, `output`, `confidence` → separate columns (queried)
- `tool_calls`, `reasoning_steps`, `sources` → JSON columns (displayed)
- Agent events → Redis Pub/Sub → WebSocket → browser

---

## Step 5 — Debate and voting

| Data | Where | Why |
|------|-------|-----|
| `debate_transcript` | PostgreSQL (JSON) | Key audit trail |
| `vote_tally` | PostgreSQL (JSON) | Permanent voting record |
| Debate round events | Redis Pub/Sub | Live browser streaming |
| Individual LLM calls | Nowhere | LangSmith captures these |

---

## Step 6 — Risk check

| Data | Where | Why |
|------|-------|-----|
| `risk_score` | PostgreSQL (Float) | Triggers Human Gate: WHERE risk_score > 8.0 |
| `human_approved` | PostgreSQL (Boolean?) | null / True / False |
| IF gate fires: approval key | Redis | Temporary polling key |
| IF gate fires: Slack message | Nowhere | Just an HTTP request to Slack |

---

## Step 7 — Final decision

| Data | Where | Why |
|------|-------|-----|
| `final_decision` | PostgreSQL (Text) | The conclusion |
| `confidence_score` | PostgreSQL (Float) | Filter: WHERE confidence < 0.6 |
| `reasoning_chain` | PostgreSQL (JSON) | Displayed as timeline |
| `completed_at` | PostgreSQL | Duration = completed_at - created_at |
| "decision_done" event | Redis Pub/Sub | Tells browser to show result |

---

## Step 8 — Long-term memory

| Data | Where | Why |
|------|-------|-----|
| Decision vector embedding | ChromaDB | Future "find similar" queries |
| Embedding metadata | ChromaDB | Knows which decision this refers to |
| All working memory | DELETED from Redis | Decision done — clear the scratchpad |

---

## The final state in PostgreSQL

**decisions table:** 1 row, all columns filled
**agent_results table:** 5 rows, all linked via `decision_id`
**task_executions table:** 4-5 rows (one per task), all `status="completed"`
**human_gate_reviews table:** 0 rows (risk was fine) OR 1 row (gate fired)

## Related Notes
- [[MADE - Database Schema]]
- [[MADE - Project Overview]]
- [[MADE - Key Concepts Glossary]]
