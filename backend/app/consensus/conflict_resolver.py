"""
Conflict Resolver — handles cases where the vote is non-decisive.

Resolution cascade (tries each in order until resolved):
  1. Request a tiebreaker analysis from the ReasoningAgent
  2. Trigger one additional focused debate round on the contested points
  3. Escalate to HumanApprovalGate (sets risk_score above threshold)
"""

# TODO: implement the three-step resolution cascade
# TODO: track resolution history in DecisionStore to detect recurring patterns
# TODO: expose resolution_strategy field in the final decision output
