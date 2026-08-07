// Shared TypeScript types — keep in sync with backend Pydantic models

export type DecisionStatus = "processing" | "completed" | "failed" | "awaiting_human";

export interface DecisionRequest {
  problem: string;
  context?: Record<string, unknown>;
  require_human_approval?: boolean;
}

export interface DecisionResponse {
  trace_id: string;
  status: DecisionStatus;
  message: string;
}

export interface AgentResult {
  agent_type: string;
  task_id: string;
  output: string;
  confidence: number;
  sources: string[];
  reasoning_steps: string[];
}

export interface BusEvent {
  trace_id: string;
  event_type: string;
  agent_type: string | null;
  payload: Record<string, unknown>;
}
