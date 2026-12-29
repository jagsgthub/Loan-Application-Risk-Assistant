from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

class Applicant(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    applicant_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    age: int = Field(gt=0, le=100)
    monthly_income: float = Field(gt=0)
    employment_type: Literal["salaried", "self-employed"]
    employment_months: int = Field(ge=0)
    credit_score: int = Field(ge=300, le=900)
    loan_amount: float = Field(gt=0)
    existing_monthly_obligations: float = Field(ge=0)
    loan_tenure_years: int = Field(ge=1, le=5)
    submitted_documents: list[str] = Field(default_factory=list)

class LoanReviewResult(BaseModel):
    applicant_summary: str
    missing_documents: list[str] = Field(default_factory=list)
    risk_indicators: list[str] = Field(default_factory=list)
    recommendation: Literal[
        "ELIGIBLE_FOR_REVIEW",
        "ADDITIONAL_INFORMATION_REQUIRED",
        "NOT_ELIGIBLE_UNDER_MOCK_POLICY"
    ]
    confidence: float = Field(ge=0, le=1)
    human_review_required: bool = True
    explanation: str
    policy_references: list[str] = Field(default_factory=list)
