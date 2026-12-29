from app.financial_calculator import calculate_emi, calculate_foir
from app.document_checker import check_documents
from app.eligibility_checker import deterministic_checks

def test_emi_and_foir():
    emi = calculate_emi(500000, 12, 5)
    assert round(emi, 2) == 11122.22
    result = calculate_foir(50000, 5000, emi)
    assert result["within_policy_limit"] is True
    assert round(result["foir_percentage"], 2) == 32.24

def test_document_checker():
    applicant = {"employment_type": "salaried", "submitted_documents": ["pan_card", "address_proof", "salary_slips"]}
    result = check_documents(applicant)
    assert "bank_statements" in result["missing_documents"]
    assert "employment_proof" in result["missing_documents"]

def test_deterministic_checks_missing_documents():
    applicant = {
        "age": 28, "monthly_income": 50000, "credit_score": 750,
        "employment_type": "salaried", "employment_months": 24,
    }
    risks, recommendation = deterministic_checks(applicant, ["bank_statements"], 32.24)
    assert recommendation == "ADDITIONAL_INFORMATION_REQUIRED"
    assert risks
