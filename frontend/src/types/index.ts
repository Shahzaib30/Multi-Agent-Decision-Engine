// Shared TypeScript types — keep in sync with backend/app/api/v1/decisions.py

export type DecisionStatus = "processing" | "awaiting_human" | "completed" | "rejected" | "expired" | "failed";
export type AgentType = "research" | "reasoning" | "risk" | "critic";

export interface DecisionSummary {
  id: string;
  problem: string;
  status: DecisionStatus;
  confidence_score: number | null;
  risk_score: number | null;
  cost_usd: number | null;   // null when a model's price is not known
  created_at: string;
  completed_at: string | null;
}

export interface Task {
  task_id: string;
  type: AgentType;
  description: string;
  depends_on: string[];
}

export interface AgentResult {
  agent_type: AgentType;
  task_id: string;
  output: string;
  confidence: number;
  sources: string[];
  error: string | null;
}

export interface Argument {
  agent_type: AgentType;
  round: number;
  position: string;
  argument: string;
  acknowledged_opposing_point: string | null;
  stance?: "own" | "challenge";   // challenge: assigned to argue the other side
}

export interface Ballot {
  agent_type: AgentType;
  ranked_options: string[];
  confidence: number;
}

export interface VoteTally {
  winner: string;
  scores: Record<string, number>;
  options: string[];
  ballots: Ballot[];
  resolution: "decisive" | "tiebreak_round" | "escalated" | "no_debate";
}

export interface Source {
  number: number;
  url: string;
  title: string;
  reliability: "high" | "medium" | "low" | null;   // null: found but not used
  why: string | null;
}

export interface Lesson {
  decision_id: string;
  problem: string;
  outcome: string;
  lesson: string;
}

export interface Review {
  triggered_by: string;
  outcome: "approved" | "rejected" | "expired" | null;
  reviewer_id: string | null;
  review_notes: string | null;
}

export interface DecisionDetail extends DecisionSummary {
  error_message: string | null;
  task_plan: Task[];
  agent_results: AgentResult[];
  debate_transcript: Argument[];
  vote_tally: VoteTally | Record<string, never>;
  final_decision: string | null;
  reasoning_chain: string[];
  sources: Source[] | null;   // null for decisions made before sources were numbered
  lessons: Lesson[] | null;
  human_gate_reviews: Review[];
  total_tokens_used: number | null;
  token_usage: Record<string, { input_tokens: number; output_tokens: number }> | null;
  total_duration_seconds: number | null;
  real_world_outcome: string | null;
}

export type BusEvent =
  | { event_type: "plan_ready"; payload: { options: string[]; tasks: Task[] } }
  | { event_type: "agent_started"; payload: { task_id: string } }
  | { event_type: "agent_completed"; payload: AgentResult }
  | { event_type: "debate_round"; payload: Argument }
  | { event_type: "vote_cast"; payload: Ballot }
  | { event_type: "consensus_reached"; payload: VoteTally }
  | { event_type: "human_gate_fired" | "decision_stored" | "error"; payload: unknown };
