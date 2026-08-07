// Hook: submit a decision and stream live agent events back
import { useState, useEffect, useCallback } from "react";
import { api } from "@/lib/api";
import { connectDecisionStream } from "@/lib/websocket";
import type { BusEvent } from "@/types";

export function useDecision() {
  const [traceId, setTraceId] = useState<string | null>(null);
  const [events, setEvents] = useState<BusEvent[]>([]);
  const [status, setStatus] = useState<"idle" | "processing" | "done">("idle");

  const submit = useCallback(async (problem: string) => {
    setEvents([]);
    setStatus("processing");
    const res = await api.submitDecision({ problem }) as any;
    setTraceId(res.trace_id);
  }, []);

  useEffect(() => {
    if (!traceId) return;
    const ws = connectDecisionStream(
      traceId,
      (event) => {
        setEvents((prev) => [...prev, event]);
        if (event.event_type === "decision_stored") setStatus("done");
      },
      () => setStatus("done"),
    );
    return () => ws.close();
  }, [traceId]);

  return { submit, traceId, events, status };
}
