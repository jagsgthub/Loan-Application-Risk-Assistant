def calculate_emi(principal: float, annual_interest_rate: float, tenure_years: int) -> float:
    if principal <= 0 or tenure_years <= 0 or annual_interest_rate < 0:
        raise ValueError("Principal and tenure must be positive; interest cannot be negative.")
    monthly_rate = annual_interest_rate / 12 / 100
    total_months = tenure_years * 12
    if monthly_rate == 0:
        emi = principal / total_months
    else:
        factor = (1 + monthly_rate) ** total_months
        emi = principal * monthly_rate * factor / (factor - 1)
    return round(emi, 2)

def calculate_foir(monthly_income: float, existing_obligations: float, new_emi: float) -> dict:
    if monthly_income <= 0:
        raise ValueError("Monthly income must be greater than zero.")
    if existing_obligations < 0 or new_emi < 0:
        raise ValueError("Obligations cannot be negative.")
    total = existing_obligations + new_emi
    percentage = (total / monthly_income) * 100
    return {
        "total_obligations": round(total, 2),
        "foir_percentage": round(percentage, 2),
        "within_policy_limit": percentage <= 50,
    }
