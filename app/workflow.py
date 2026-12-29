from typing import TypedDict, Any
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from app.guardrails import validate_applicant_input
from app.document_checker import check_documents
from app.retrieve_policy import retrieve_policy
from app.financial_calculator import calculate_emi, calculate_foir
from app.eligibility_checker import INTEREST_RATES, deterministic_checks, create_ai_assessment
from app.human_review import human_approval_node

class LoanState(TypedDict, total=False):
    applicant: dict
    input_valid: bool
    errors: list[str]
    documents_complete: bool
    missing_documents: list[str]
    policy_context: list[str]
    financials: dict
    risk_indicators: list[str]
    recommendation: str
    ai_assessment: dict
    reviewer_decision: str

def input_guardrail_node(state: LoanState):
    result = validate_applicant_input(state["applicant"])
    return {"input_valid": result["valid"], "errors": result["errors"]}

def document_checker_node(state: LoanState):
    result = check_documents(state["applicant"])
    return {
        "documents_complete": result["documents_complete"],
        "missing_documents": result["missing_documents"],
    }

def policy_retrieval_node(state: LoanState):
    applicant = state["applicant"]
    query = (
        f"Loan eligibility for age {applicant['age']}, income {applicant['monthly_income']}, "
        f"credit score {applicant['credit_score']}, employment {applicant['employment_type']} "
        f"for {applicant['employment_months']} months; required documents, interest rates, FOIR."
    )
    return {"policy_context": retrieve_policy(query, k=5)}

def financial_calculation_node(state: LoanState):
    applicant = state["applicant"]
    rate = INTEREST_RATES[applicant["loan_tenure_years"]]
    emi = calculate_emi(applicant["loan_amount"], rate, applicant["loan_tenure_years"])
    foir = calculate_foir(applicant["monthly_income"], applicant["existing_monthly_obligations"], emi)
    return {"financials": {
        "annual_interest_rate": rate,
        "monthly_emi": emi,
        "existing_monthly_obligations": applicant["existing_monthly_obligations"],
        "total_monthly_obligations": foir["total_obligations"],
        "foir_percentage": foir["foir_percentage"],
        "foir_within_policy_limit": foir["within_policy_limit"],
    }}

def eligibility_node(state: LoanState):
    applicant = state["applicant"]
    risks, recommendation = deterministic_checks(
        applicant,
        state.get("missing_documents", []),
        state["financials"]["foir_percentage"],
    )
    assessment = create_ai_assessment(
        applicant, state.get("policy_context", []), risks, recommendation,
        state.get("missing_documents", []),
    )
    return {
        "risk_indicators": risks,
        "recommendation": recommendation,
        "ai_assessment": assessment,
    }

def route_after_input(state: LoanState):
    return "documents" if state["input_valid"] else "end"

def route_after_documents(state: LoanState):
    return "review_missing" if not state["documents_complete"] else "policy"

def route_after_eligibility(state: LoanState):
    # All cases go to a human reviewer; AI cannot finalize the lending decision.
    return "human_review"

builder = StateGraph(LoanState)
builder.add_node("input_guardrails", input_guardrail_node)
builder.add_node("document_checker", document_checker_node)
builder.add_node("policy_retrieval", policy_retrieval_node)
builder.add_node("financial_calculation", financial_calculation_node)
builder.add_node("eligibility_checker", eligibility_node)
builder.add_node("human_review_missing", human_approval_node)
builder.add_node("human_review", human_approval_node)

builder.add_edge(START, "input_guardrails")
builder.add_conditional_edges("input_guardrails", route_after_input, {
    "documents": "document_checker", "end": END
})
builder.add_conditional_edges("document_checker", route_after_documents, {
    "review_missing": "human_review_missing", "policy": "policy_retrieval"
})
builder.add_edge("policy_retrieval", "financial_calculation")
builder.add_edge("financial_calculation", "eligibility_checker")
builder.add_conditional_edges("eligibility_checker", route_after_eligibility, {
    "human_review": "human_review"
})
builder.add_edge("human_review_missing", END)
builder.add_edge("human_review", END)

checkpointer = MemorySaver()
loan_workflow = builder.compile(checkpointer=checkpointer)

def start_review(applicant: dict, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    return loan_workflow.invoke({"applicant": applicant}, config=config)

def submit_human_decision(decision: str, thread_id: str):
    allowed = {"APPROVE", "REJECT", "REQUEST_MORE_INFO"}
    decision = decision.strip().upper()
    if decision not in allowed:
        raise ValueError(f"Decision must be one of: {', '.join(sorted(allowed))}")
    config = {"configurable": {"thread_id": thread_id}}
    return loan_workflow.invoke(Command(resume={"reviewer_decision": decision}), config=config)
