"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { STATUS_LABEL } from "@/lib/status";
import type { DecisionSummary } from "@/types";

export default function HomePage() {
  const router = useRouter();
  const [past, setPast] = useState<DecisionSummary[]>([]);
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    api.list().then((r) => setPast(r.decisions), (e: Error) => setError(e.message));
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const background = String(form.get("background")).trim();
    setSending(true);
    setError("");
    try {
      const { trace_id } = await api.submit(
        String(form.get("problem")).trim(),
        background ? { background } : {},
        form.get("approval") === "on",
        form.get("quick") !== "on",
      );
      router.push(`/decisions/${trace_id}`);
    } catch (e) {
      setError((e as Error).message);
      setSending(false);
    }
  }

  return (
    <>
      <form className="ask" onSubmit={submit}>
        <h1>
          <label htmlFor="problem">What do you need to decide?</label>
        </h1>
        <p className="lead">
          Agents research it, argue about it and vote. You see every argument, and anything risky or
          uncertain waits for your approval.
        </p>
        <textarea
          id="problem"
          name="problem"
          rows={3}
          minLength={10}
          required
          placeholder="Should we move our API from a monolith to services this year?"
        />
        <label htmlFor="background">Background the agents should know (optional)</label>
        <textarea
          id="background"
          name="background"
          rows={3}
          placeholder="Team of 6, about 2,000 requests a minute, deploys take 40 minutes"
        />
        <label className="check">
          <input type="checkbox" name="approval" /> Wait for my approval, even if the risk is low
        </label>
        <label className="check">
          <input type="checkbox" name="quick" /> Skip the debate. One agent chooses from the research, which
          uses fewer tokens
        </label>
        <button disabled={sending}>{sending ? "Starting…" : "Start"}</button>
        {error && <p className="problem" role="alert">{error}</p>}
      </form>

      {past.length > 0 && (
        <section>
          <h2>Past decisions</h2>
          <ul className="past">
            {past.map((d) => (
              <li key={d.id}>
                <Link href={`/decisions/${d.id}`}>{d.problem}</Link>
                <span className={`status ${d.status}`}>{STATUS_LABEL[d.status]}</span>
                <time dateTime={d.created_at}>{new Date(d.created_at).toLocaleDateString()}</time>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
