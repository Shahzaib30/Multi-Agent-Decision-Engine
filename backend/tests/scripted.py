"""A full set of fake LLM replies: enough to run one decision from start to finish."""

from tests.fakes import FakeLLM

PLAN = {
    "options": ["Launch", "Wait"],
    "tasks": [
        {"task_id": "t1", "type": "research", "description": "Market demand"},
        {"task_id": "t2", "type": "risk", "description": "Launch risks", "depends_on": ["t1"]},
        {
            "task_id": "t3",
            "type": "reasoning",
            "description": "Weigh options",
            "depends_on": ["t1"],
        },
    ],
}


def scripted_llm(risk_score: float = 3.0, confidence: float = 0.9, **overrides) -> FakeLLM:
    finding = {"output": "Demand is up.", "confidence": 0.8, "reasoning_steps": ["looked"]}
    speech = {
        "position": "Launch",
        "argument": "Now is the time",
        "acknowledged_opposing_point": "Cost",
    }
    handlers = {
        "DecisionPlan": lambda s, u: PLAN,
        "Finding": lambda s, u: finding,
        "RiskFinding": lambda s, u: {**finding, "risk_score": risk_score},
        "Argument": lambda s, u: speech,
        "Rebuttal": lambda s, u: speech,
        "Challenge": lambda s, u: {"position": "Wait", "argument": "Waiting costs little"},
        "Ballot": lambda s, u: {"ranked_options": ["Launch", "Wait"], "confidence": confidence},
        "Synthesis": lambda s, u: {
            "decision": "Launch in Q3.",
            "reasoning_chain": ["Demand is up"],
        },
    }
    return FakeLLM(**{**handlers, **overrides})
