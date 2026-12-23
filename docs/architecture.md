# MADE architecture

The README gives the overview. This file records the main design decisions and why they were made.

## LangGraph for the workflow

- The decision is a fixed sequence of steps: plan, run agents, debate and vote, write, review, store. LangGraph models that directly.
- Each step is checkpointed in Postgres. If the server stops mid-decision, the decision continues from its last finished step after a restart. This was tested by killing the server during a debate.
- The human review uses LangGraph's `interrupt`. The decision pauses with no process waiting, and continues when the review arrives.

## One model wrapper

All model calls go through `app/llm.py`. It asks for JSON that matches a schema, validates the reply, and retries once with the validation error. It fails immediately, without a retry, when the model ran out of output tokens or declined to answer, because asking again would give the same result.

The reply format never asks a model for its "reasoning steps". That wording is declined by a safety filter on current Claude models (`reasoning_extraction`), which made about one analysis task in eight fail. Agents return "key points" instead.

The output limit includes the model's thinking. With the limit at 8,192 tokens, one analysis task spent the whole limit on thinking and returned nothing. The default is now 16,000.

## Agents do not talk to each other directly

An agent receives the question, the options and the findings of the tasks it depends on. Tasks with no dependency on each other run in parallel. A failed task is recorded and the decision continues without it.

## Consensus

- Debate positions and votes are limited to the planned options by the reply schema, so an agent cannot invent a new option mid-debate.
- A rebuttal must contain the strongest opposing point. The schema rejects a rebuttal without one.
- If round 1 is unanimous, the Critic is assigned to argue the best alternative in round 2. The speech is marked as assigned (`stance: "challenge"`) and does not change the Critic's recorded position or vote.
- The debate is optional per decision. Without it, the reasoning agent chooses an option from the findings and the result is marked `no_debate`. Measurements showed the debate did not improve answers, so it is a choice, not a fixed cost.
- Optionally (`DEBATE_PRIVATE_RESEARCH`), each debater runs one web search from its own angle first. Only that debater sees the results, so the evidence enters the debate only when it is argued.
- Votes are ranked. Points are weighted by each agent's stated confidence. A lead under 15% triggers one tiebreak round. If it is still close, the decision goes to a person.

## Live progress

Progress events are kept in memory per decision and sent over a WebSocket. A client that connects late receives the history first. After a restart the history is gone, so the page loads the stored decision from the database instead.

## Storage

Postgres holds decisions, agent results, debate rounds and human reviews. Tests use a SQLite file per test.

## Memory

The first graph node, `recall`, looks for lessons before any planning happens. Past decisions with a recorded outcome are ranked by the topic words they share with the new problem, which costs nothing. If any pass, one model call keeps those whose outcome is relevant and writes a lesson for each. The lessons are stored in the graph state and added to the prompts of the planner, every agent, the debate and the synthesizer. Loading or model errors return no lessons, so memory can never fail a decision.

Word overlap was chosen over embeddings because the Anthropic API has no embedding model, and a second provider and a vector database were not worth adding for the few dozen decisions a single user records. The model call does the real relevance judgment.

## Citations

Each research task numbers its own search results from 1 and cites them in its text. When the task finishes, `SourceList` gives every URL one number for the whole decision and rewrites the citations in that task's text, before any later task reads it. Later agents are told to keep the numbers next to the facts they repeat. After the synthesizer writes the decision, citations of numbers that are not in the list are removed. The list, with each source's reliability rating, is saved with the decision.

## Access, limits and cost

One shared password protects the app (`ACCESS_PASSWORD`). Signing in sets an HttpOnly cookie that holds an expiry time and an HMAC signature made with `SECRET_KEY`, so the server keeps no session table. The decisions API and the WebSocket both check it. Rate limits are sliding windows kept in memory, per client address.

Token use is counted with a context variable. Each graph node runs inside a meter, every model call made during the node adds its input and output tokens under the model's name, and the node returns the total as part of its state update. This also covers calls made in parallel tasks, and it survives a restart because the totals live in the checkpointed state. Prices are a table in `app/usage.py`.

A background task checks once a minute for reviews past their time limit and closes them as expired.

## Planned, not built

Redis, ChromaDB, Prometheus and Grafana are in `docker-compose.yml` under the `later` profile. Nothing uses them yet. They are for memory of past decisions and for dashboards. The API already serves totals for Prometheus at `/api/v1/metrics`.
