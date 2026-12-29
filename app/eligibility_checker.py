from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from app.schemas import LoanReviewResult
from app.guardrails import validate_ai_recommendation

INTEREST_RATES = {1: 10.0, 2: 10.5, 3: 11.0, 4: 11.5, 5: 12.0}

def deterministic_checks(applicant: dict, missing_documents: list, foir_percentage: float) -> tuple[list, str]:
    risks = []
    if applicant["age"] < 21 or applicant["age"] > 60:
        risks.append("Age is outside the mock policy range of 21–60 years.")
    if applicant["monthly_income"] < 25000:
        risks.append("Monthly income is below the mock policy minimum of INR 25,000.")
    if applicant["credit_score"] < 650:
        risks.append("Credit score is below the mock policy minimum of 650.")
    minimum_months = 6 if applicant["employment_type"] == "salaried" else 24
    if applicant["employment_months"] < minimum_months:
        risks.append(f"Employment/business duration is below the required {minimum_months} months.")
    if foir_percentage > 50:
        risks.append(f"FOIR is {foir_percentage:.2f}%, above the mock policy limit of 50%.")
    if missing_documents:
        risks.append("Required documents are missing: " + ", ".join(missing_documents) + ".")
    hard_fail = any(
        "below the mock policy" in risk or "below the required" in risk or "above the mock policy" in risk
        for risk in risks
    )
    if missing_documents:
        recommendation = "ADDITIONAL_INFORMATION_REQUIRED"
    elif hard_fail:
        recommendation = "NOT_ELIGIBLE_UNDER_MOCK_POLICY"
    else:
        recommendation = "ELIGIBLE_FOR_REVIEW"
    return risks, recommendation

def create_ai_assessment(applicant: dict, policy_context: list, risks: list, recommendation: str, missing_documents: list) -> dict:
    context = "\\n\\n".join(policy_context)
    try:
        llm = ChatOllama(model="llama3.2", temperature=0)
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an assistant supporting a human loan officer.
Use only the supplied policy context and applicant facts. Do not invent facts.
You must not approve or reject a loan. Explain the deterministic recommendation supplied.
Always set human_review_required to true. Return policy references as short policy clauses.
"""),
            ("human", """Applicant facts: {applicant}
Retrieved policy context: {policy_context}
Python rule-check risks: {risks}
Python rule-check recommendation: {recommendation}
Missing documents: {missing_documents}
Return the required structured LoanReviewResult."""),
        ])
        chain = prompt | llm.with_structured_output(LoanReviewResult)
        result = chain.invoke({
            "applicant": applicant,
            "policy_context": context,
            "risks": risks,
            "recommendation": recommendation,
            "missing_documents": missing_documents,
        })
        output = result.model_dump()
        output["recommendation"] = recommendation
        output["risk_indicators"] = risks
        output["missing_documents"] = missing_documents
        output["human_review_required"] = True
        if not validate_ai_recommendation(output["recommendation"])["valid"]:
            raise ValueError("AI recommendation failed output guardrail.")
        return output
    except Exception as exc:
        # Deterministic rule output remains available if local LLM is unavailable.
        return {
            "applicant_summary": (
                f"{applicant['name']} (ID: {applicant['applicant_id']}) has requested "
                f"INR {applicant['loan_amount']:,.2f} over {applicant['loan_tenure_years']} year(s)."
            ),
            "missing_documents": missing_documents,
            "risk_indicators": risks,
            "recommendation": recommendation,
            "confidence": 0.55,
            "human_review_required": True,
            "explanation": f"Rule-based assessment generated. LLM explanation unavailable: {type(exc).__name__}.",
            "policy_references": ["Mock policy eligibility, document, FOIR and human approval sections."],
        }
