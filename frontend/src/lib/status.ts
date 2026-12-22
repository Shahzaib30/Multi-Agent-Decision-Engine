import type { DecisionStatus } from "@/types";

export const STATUS_LABEL: Record<DecisionStatus, string> = {
  processing: "In progress",
  awaiting_human: "Needs your review",
  completed: "Decided",
  rejected: "Rejected by reviewer",
  expired: "Review ran out of time",
  failed: "Failed",
};
