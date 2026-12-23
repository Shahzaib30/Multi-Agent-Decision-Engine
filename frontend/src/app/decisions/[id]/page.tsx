"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { type FormEvent, useState } from "react";
import { Cited, SourceList, usedSources } from "@/components/Cited";
import { Agent, Floor } from "@/components/Floor";
import { api } from "@/lib/api";
import { STATUS_LABEL } from "@/lib/status";
import { type Progress, useDecision } from "@/lib/useDecision";
import type { DecisionDetail } from "@/types";

export default function DecisionPage() {
  const { id } = useParams<{ id: string }>();
  const { decision, progress, error, refresh, review } = useDecision(id);

  if (!decision) return <p role="status">{error ?? "Loading…"}</p>;
  const settled = decision.status !== "processing";
  const sources = usedSources(decision.sources, [decision.final_decision ?? "", ...decision.reasoning_chain]);
  const lessons = decision.lessons ?? [];

  return (
    <>
      <h1>{decision.problem}</h1>
      <p role="status">
        <span className={`status ${decision.status}`}>{STATUS_LABEL[decision.status]}</span>
        {settled ? <Figures decision={decision} /> : <span> {currentStep(progress)}</span>}
      </p>
      {error && <p className="problem" role="alert">{error}</p>}
      {decision.error_message && <p className="problem">{decision.error_message}</p>}
      {decision.status === "expired" && (
        <p className="problem">Nobody approved or rejected this in time, so it was closed. Start it again for a new decision.</p>
      )}

      {settled && decision.final_decision && (
        <section className="verdict">
          <h2>{decision.status === "completed" ? "Decision" : "Proposed decision"}</h2>
          <p className="prose"><Cited text={decision.final_decision} sources={sources} /></p>
          <SourceList sources={sources} />
          {decision.status === "awaiting_human" && <ReviewForm decision={decision} onReview={review} />}
        </section>
      )}

      {lessons.length > 0 && (
        <section>
          <h2>Learned from past decisions</h2>
          <ul className="lessons">
            {lessons.map((l) => (
              <li key={l.decision_id}>
                <p>{l.lesson}</p>
                <p className="from">
                  From <Link href={`/decisions/${l.decision_id}`}>{l.problem}</Link> What happened: {l.outcome}
                </p>
              </li>
            ))}
          </ul>
        </section>
      )}

      {(progress.options.length > 0 || progress.debate.length > 0) && (
        <section>
          <h2>{progress.tally?.resolution === "no_debate" ? "The options" : "The debate"}</h2>
          {progress.tally?.resolution === "no_debate" && (
            <p>The debate was skipped. One agent chose from the findings.</p>
          )}
          <Floor progress={progress} />
        </section>
      )}

      {progress.tasks.length > 0 && (
        <section>
          <h2>What the agents found</h2>
          {progress.tasks.map((task) => {
            const result = progress.results[task.task_id];
            return (
              <details key={task.task_id} className="finding">
                <summary>
                  <Agent type={task.type} /> {task.description}
                  <small>{!result ? "Waiting" : result === "running" ? "Working…" : result.error ? "Failed" : "Done"}</small>
                </summary>
                {result && result !== "running" && (
                  <>
                    <p className="prose">{result.error ?? <Cited text={result.output} sources={sources} />}</p>
                    <ul>
                      {result.sources.filter((s) => /^https?:/.test(s)).map((s) => (
                        <li key={s}><a href={s} target="_blank" rel="noreferrer">{new URL(s).hostname}</a></li>
                      ))}
                    </ul>
                  </>
                )}
              </details>
            );
          })}
        </section>
      )}

      {settled && decision.reasoning_chain.length > 0 && (
        <section>
          <h2>How it got there</h2>
          <ol className="chain">{decision.reasoning_chain.map((step, i) => <li key={i}><Cited text={step} sources={sources} /></li>)}</ol>
        </section>
      )}

      {decision.status === "completed" && <Outcome decision={decision} onSaved={refresh} />}
    </>
  );
}

function currentStep({ tasks, debate, ballots, tally }: Progress): string {
  if (tally) return "Writing up the decision";
  if (ballots.length) return "Agents are voting";
  if (debate.length) return "Agents are debating";
  if (tasks.length) return "Agents are gathering evidence";
  return "Working out the options";
}

function Figures({ decision: d }: { decision: DecisionDetail }) {
  const parts = [
    d.confidence_score !== null && `${Math.round(d.confidence_score * 100)}% confidence`,
    d.risk_score !== null && `risk ${d.risk_score} out of 10`,
    d.total_duration_seconds !== null && `took ${Math.round(d.total_duration_seconds)} seconds`,
    tokens(d),
    d.cost_usd !== null && `cost $${d.cost_usd.toFixed(2)}`,
  ].filter(Boolean);
  return <span> {parts.join(", ")}</span>;
}

function tokens(d: DecisionDetail): string | false {
  const used = Object.values(d.token_usage ?? {});
  if (used.length === 0) return d.total_tokens_used !== null && `${d.total_tokens_used.toLocaleString()} tokens`;
  const sum = (key: "input_tokens" | "output_tokens") => used.reduce((n, u) => n + u[key], 0).toLocaleString();
  return `${sum("input_tokens")} tokens read and ${sum("output_tokens")} written`;
}

function ReviewForm({ decision, onReview }: {
  decision: DecisionDetail;
  onReview: (approved: boolean, notes: string) => Promise<void>;
}) {
  const [notes, setNotes] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const open = decision.human_gate_reviews.find((r) => r.outcome === null);
  const isSecondTry = decision.human_gate_reviews.length > 1;

  async function answer(approved: boolean) {
    setSending(true);
    try {
      await onReview(approved, notes);
    } catch (e) {
      setError((e as Error).message);
      setSending(false);
    }
  }

  return (
    <div className="review">
      <h3>Your review is needed</h3>
      <p>{open?.triggered_by}.</p>
      <label htmlFor="notes">
        Notes {isSecondTry ? "(saved with the decision)" : "(if you reject, the agents try once more using these)"}
      </label>
      <textarea id="notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
      <button disabled={sending} onClick={() => answer(true)}>Approve</button>
      <button disabled={sending} className="quiet" onClick={() => answer(false)}>Reject</button>
      {error && <p className="problem" role="alert">{error}</p>}
    </div>
  );
}

function Outcome({ decision, onSaved }: { decision: DecisionDetail; onSaved: () => void }) {
  const [error, setError] = useState("");

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const outcome = String(new FormData(event.currentTarget).get("outcome")).trim();
    await api.recordOutcome(decision.id, outcome).then(onSaved, (e: Error) => setError(e.message));
  }

  return (
    <section>
      <h2>What happened in the end?</h2>
      {decision.real_world_outcome ? (
        <p className="prose">{decision.real_world_outcome}</p>
      ) : (
        <form onSubmit={save}>
          <label htmlFor="outcome">Come back once you know how it turned out. Your answer is used when a similar question comes up later.</label>
          <textarea id="outcome" name="outcome" rows={2} required />
          <button>Save outcome</button>
        </form>
      )}
      {error && <p className="problem" role="alert">{error}</p>}
    </section>
  );
}
