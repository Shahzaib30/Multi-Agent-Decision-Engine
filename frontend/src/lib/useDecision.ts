// Follows one decision: live events while it runs, the stored record once it pauses or ends.
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { AgentResult, Argument, Ballot, BusEvent, DecisionDetail, Task, VoteTally } from "@/types";

export interface Progress {
  options: string[];
  tasks: Task[];
  results: Record<string, AgentResult | "running">;
  debate: Argument[];
  ballots: Ballot[];
  tally: VoteTally | null;
}

const EMPTY: Progress = { options: [], tasks: [], results: {}, debate: [], ballots: [], tally: null };

function applyEvent(p: Progress, e: BusEvent): Progress {
  switch (e.event_type) {
    case "plan_ready":   // also sent when a rejected decision is planned again, so start clean
      return { ...EMPTY, options: e.payload.options, tasks: e.payload.tasks };
    case "agent_started":
      return { ...p, results: { ...p.results, [e.payload.task_id]: "running" } };
    case "agent_completed":
      return { ...p, results: { ...p.results, [e.payload.task_id]: e.payload } };
    case "debate_round":   // a round after a vote is a tiebreak: those ballots are void
      return { ...p, debate: [...p.debate, e.payload], ballots: [] };
    case "vote_cast":
      return { ...p, ballots: [...p.ballots, e.payload] };
    case "consensus_reached":
      return { ...p, tally: e.payload, options: e.payload.options };
    default:
      return p;
  }
}

function fromRecord(d: DecisionDetail): Progress {
  const tally = "winner" in d.vote_tally ? (d.vote_tally as VoteTally) : null;
  return {
    options: tally?.options ?? [],
    tasks: d.task_plan,
    results: Object.fromEntries(d.agent_results.map((r) => [r.task_id, r])),
    debate: d.debate_transcript,
    ballots: tally?.ballots ?? [],
    tally,
  };
}

export function useDecision(id: string) {
  const [decision, setDecision] = useState<DecisionDetail | null>(null);
  const [live, setLive] = useState<Progress>(EMPTY);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(
    () => api.get(id).then((d) => { setDecision(d); setError(null); }, (e: Error) => setError(e.message)),
    [id],
  );

  useEffect(() => {
    let socket: WebSocket;
    let retry: ReturnType<typeof setTimeout>;
    let finished = false;

    function connect() {
      setLive(EMPTY);   // the server replays every event from the start
      socket = new WebSocket(`${process.env.NEXT_PUBLIC_WS_URL}/api/v1/ws/${id}`);
      socket.onmessage = (msg) => {
        const event: BusEvent = JSON.parse(msg.data);
        setLive((p) => applyEvent(p, event));
        if (event.event_type === "decision_stored" || event.event_type === "error") finished = true;
        if (finished || event.event_type === "human_gate_fired") refresh();
      };
      socket.onclose = () => {
        if (!finished) retry = setTimeout(() => { refresh(); connect(); }, 2000);
      };
    }

    refresh();
    connect();
    return () => {
      finished = true;
      clearTimeout(retry);
      socket.close();
    };
  }, [id, refresh]);

  async function review(approved: boolean, notes: string) {
    await api.review(id, approved, notes);
    setDecision((d) => d && { ...d, status: "processing" });
  }

  const progress = decision && decision.status !== "processing" ? fromRecord(decision) : live;
  return { decision, progress, error, refresh, review };
}
