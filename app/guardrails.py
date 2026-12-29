from app.schemas import Applicant

ALLOWED_RECOMMENDATIONS = {
    "ELIGIBLE_FOR_REVIEW",
    "ADDITIONAL_INFORMATION_REQUIRED",
    "NOT_ELIGIBLE_UNDER_MOCK_POLICY",
}

def validate_applicant_input(data: dict) -> dict:
    errors = []
    try:
        applicant = Applicant.model_validate(data)
    except Exception as exc:
        return {"valid": False, "errors": [str(exc)]}

    if not applicant.name.strip():
        errors.append("Applicant name is required.")
    if not applicant.applicant_id.strip():
        errors.append("Applicant ID is required.")
    if not 21 <= applicant.age <= 60:
        errors.append("Applicant age must be between 21 and 60.")
    if applicant.loan_tenure_years not in range(1, 6):
        errors.append("Loan tenure must be between 1 and 5 years.")
    return {"valid": not errors, "errors": errors}

def validate_ai_recommendation(recommendation: str) -> dict:
    if recommendation not in ALLOWED_RECOMMENDATIONS:
        return {"valid": False, "message": "Unauthorized recommendation detected."}
    return {"valid": True, "message": "Recommendation passed output validation."}
