---
tags: [MADE, database, postgresql, sqlalchemy, schema]
created: 2026-08-16
status: active
type: reference
---

# MADE — Database Schema

Location: `backend/app/db/models.py`

## The 4 Tables

### 1. `decisions` — main record
One row = one complete decision from submission to final answer.
Starts mostly empty and gets filled in as the system works.

**Key columns:**
| Column | Type | Rule | Purpose |
|--------|------|------|---------|
| `id` | String(36) | PK | trace_id like "dec_abc123" |
| `problem` | Text | NOT NULL | The user's question |
| `status` | String(50) | default="processing" | Current lifecycle state |
| `confidence_score` | Float | nullable | Separate column — queried by |
| `risk_score` | Float | nullable | Separate column — triggers Human Gate |
| `debate_transcript` | JSON | default=list | Full debate — displayed not queried |
| `vote_tally` | JSON | default=dict | Voting result dict |
| `human_approved` | Boolean | nullable | null/True/False |
| `real_world_outcome` | Text | nullable | Filled in months later — feedback loop |

**Status lifecycle:**
`processing` → `decomposing` → `running_agents` → `debating` → `voting` → `awaiting_human` → `completed` | `failed`

---

### 2. `agent_results` — agent outputs
One row per agent per decision. A single decision = **5 rows** here.

**Key columns:**
| Column | Type | Rule | Purpose |
|--------|------|------|---------|
| `id` | Integer | PK, autoincrement | PostgreSQL generates this |
| `decision_id` | String(36) | FK → decisions.id | Links to parent decision |
| `agent_type` | String(50) | NOT NULL | "research"\|"reasoning"\|"critic"\|"risk"\|"synthesizer" |
| `output` | Text | NOT NULL | Must be Text — reports are long |
| `confidence` | Float | NOT NULL | Used in voting calculation |
| `sources` | JSON | default=list | URLs — displayed not queried |
| `tool_calls` | JSON | default=list | Full tool call history |

---

### 3. `task_executions` — orchestrator progress tracker
One row per sub-task. Lets the orchestrator know what's done and what's pending.

**Key columns:**
| Column | Type | Purpose |
|--------|------|---------|
| `task_id` | String | e.g. "t1_research_market" |
| `task_type` | String | "research"\|"reasoning"\|"critic"\|"risk"\|"synthesize" |
| `assigned_agent` | String? | nullable — set by AgentRouter |
| `status` | String(50) | "pending"\|"running"\|"completed"\|"failed" |
| `depends_on` | JSON | task_ids that must finish first |

---

### 4. `human_gate_reviews` — human approval audit trail
One row each time the Human Gate fires. Most decisions = 0 rows here.

**Key columns:**
| Column | Type | Purpose |
|--------|------|---------|
| `triggered_by` | String | "risk_score_exceeded"\|"confidence_below_floor" |
| `risk_score_at_trigger` | Float | Snapshot at time of trigger |
| `outcome` | String? | "approved"\|"rejected"\|"timeout" |
| `reviewer_notes` | Text? | Human's comment |
| `timeout_at` | DateTime? | When waiting expires |

## SQLAlchemy Rules (the ones I always forget)

> [!warning] Critical rules — memorise these
> 1. `nullable=True` → MUST use `Mapped[Optional[type]]`
> 2. `nullable=False` → use plain `Mapped[type]`
> 3. Never use `default={}` or `default=[]` → use `default=dict` and `default=list`
> 4. Long text → always `Text`, never `String` (String truncates at 255)
> 5. Type hint and column definition must always agree

```python
# WRONG — nullable but type says never None
confidence: Mapped[float] = mapped_column(Float, nullable=True)

# CORRECT
confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

# WRONG — mutable default (shared across all rows!)
context: Mapped[dict] = mapped_column(JSON, default={})

# CORRECT — function reference, called fresh per row
context: Mapped[dict] = mapped_column(JSON, default=dict)
```

## When to use JSON vs separate column

```
Will I filter/sort/query by this?   YES → separate column
Will I only display it?             YES → JSON column
Does it belong to one decision?     YES → column in decisions
Does it belong to many decisions?   YES → separate table with ForeignKey
```

## How relationships work

`relationship()` creates zero database columns — it's a Python shortcut only.

```python
# In Decision:
agent_results: Mapped[list["AgentResult"]] = relationship(
    back_populates="decision",
    cascade="all, delete-orphan"  # delete decision → auto-delete its agent_results
)

# In AgentResult:
decision: Mapped["Decision"] = relationship(back_populates="agent_results")
# back_populates strings must exactly match the attribute names
```

## Related Notes
- [[MADE - Alembic Migrations]]
- [[MADE - Project Overview]]
