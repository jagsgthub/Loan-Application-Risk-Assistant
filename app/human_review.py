
from langgraph.types import interrupt

def human_approval_node(state: dict) -> dict:
    recommendation = state.get(
        "recommendation",
        "ADDITIONAL_INFORMATION_REQUIRED"
    )

    review_payload = {
        "message": "Human loan officer review is mandatory. AI has not made a lending decision.",
        "applicant": state["applicant"],
        "recommendation": recommendation,
        "missing_documents": state.get("missing_documents", []),
        "risk_indicators": state.get("risk_indicators", []),
        "financials": state.get("financials", {}),
        "ai_assessment": state.get("ai_assessment", {}),
        "policy_context": state.get("policy_context", []),
    }

    decision = interrupt(review_payload)

    return {"reviewer_decision": decision}
