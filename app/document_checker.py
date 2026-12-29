def check_documents(applicant: dict) -> dict:
    required = ["pan_card", "address_proof", "bank_statements"]
    if applicant["employment_type"] == "salaried":
        required += ["salary_slips", "employment_proof"]
    else:
        required += ["income_tax_returns", "business_registration"]

    submitted = {str(item).strip().lower() for item in applicant.get("submitted_documents", [])}
    missing = [doc for doc in required if doc not in submitted]
    return {
        "documents_complete": len(missing) == 0,
        "required_documents": required,
        "missing_documents": missing,
    }
