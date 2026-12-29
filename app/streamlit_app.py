import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
    
import json
import uuid
import streamlit as st
from pydantic import ValidationError
from app.schemas import Applicant
from app.workflow import start_review, submit_human_decision

st.set_page_config(page_title="Loan Application Risk Assistant", page_icon="🏦", layout="wide")
st.title("🏦 Loan Application Risk Assistant")
st.caption("AI-assisted review | Mock educational policy | Final decision remains with a human loan officer.")

if "pending_thread" not in st.session_state:
    st.session_state.pending_thread = None
if "pending_result" not in st.session_state:
    st.session_state.pending_result = None
if "review_history" not in st.session_state:
    st.session_state.review_history = []

DOC_LABELS = {
    "pan_card": "PAN Card",
    "address_proof": "Aadhaar / Address Proof",
    "bank_statements": "Last 6 months Bank Statements",
    "salary_slips": "Last 3 months Salary Slips",
    "employment_proof": "Employment Proof",
    "income_tax_returns": "Last 2 years ITR",
    "business_registration": "Business Registration Proof",
}

with st.sidebar:
    st.header("About this prototype")
    st.write("Uses local Ollama, LangChain, LangGraph and ChromaDB RAG.")
    st.warning("Mock policy only. Not for real lending decisions.")
    st.subheader("Review history")
    if not st.session_state.review_history:
        st.caption("No completed reviews yet.")
    for item in reversed(st.session_state.review_history[-10:]):
        st.write(f"**{item['applicant_id']}** — {item['decision']}")

tab1, tab2 = st.tabs(["New application review", "Review history"])
with tab1:
    st.subheader("Applicant details")
    with st.form("loan_application_form"):
        c1, c2 = st.columns(2)
        with c1:
            applicant_id = st.text_input("Applicant ID", "LA001")
            name = st.text_input("Applicant name", "Rahul Sharma")
            age = st.number_input("Age", min_value=1, max_value=100, value=28)
            monthly_income = st.number_input("Monthly income (INR)", min_value=1.0, value=50000.0, step=1000.0)
            employment_type = st.selectbox("Employment type", ["salaried", "self-employed"])
            employment_months = st.number_input("Employment / business duration (months)", min_value=0, value=24)
        with c2:
            credit_score = st.number_input("Credit score", min_value=300, max_value=900, value=750)
            loan_amount = st.number_input("Loan amount (INR)", min_value=1.0, value=500000.0, step=10000.0)
            existing_obligations = st.number_input("Existing monthly obligations (INR)", min_value=0.0, value=5000.0, step=500.0)
            tenure = st.selectbox("Loan tenure (years)", [1, 2, 3, 4, 5], index=4)
        st.markdown("**Documents received**")
        relevant_docs = ["pan_card", "address_proof", "bank_statements"]
        if employment_type == "salaried":
            relevant_docs += ["salary_slips", "employment_proof"]
        else:
            relevant_docs += ["income_tax_returns", "business_registration"]
        selected_docs = []
        doc_cols = st.columns(2)
        for idx, doc in enumerate(relevant_docs):
            with doc_cols[idx % 2]:
                if st.checkbox(DOC_LABELS[doc], value=(doc in ["pan_card", "address_proof", "salary_slips"])):
                    selected_docs.append(doc)
        submitted = st.form_submit_button("Run AI-assisted review", type="primary")

    if submitted:
        applicant_data = {
            "applicant_id": applicant_id, "name": name, "age": int(age),
            "monthly_income": monthly_income, "employment_type": employment_type,
            "employment_months": int(employment_months), "credit_score": int(credit_score),
            "loan_amount": loan_amount, "existing_monthly_obligations": existing_obligations,
            "loan_tenure_years": int(tenure), "submitted_documents": selected_docs,
        }
        try:
            applicant = Applicant.model_validate(applicant_data)
            thread_id = str(uuid.uuid4())
            with st.spinner("Checking documents, retrieving policy and analysing application..."):
                result = start_review(applicant.model_dump(), thread_id)
            if result.get("__interrupt__"):
                st.session_state.pending_thread = thread_id
                st.session_state.pending_result = result
                st.success("Review prepared. Human decision is required below.")
            elif result.get("errors"):
                st.error("Input validation failed: " + "; ".join(result["errors"]))
        except ValidationError as exc:
            st.error("Please correct the input: " + str(exc))
        except Exception as exc:
            st.error(f"Workflow error: {exc}")
            st.info("Check that Ollama is running and the policy vector database has been built.")

    if st.session_state.pending_result:
        pending = st.session_state.pending_result
        payload = pending["__interrupt__"][0].value
        st.divider()
        st.subheader("Human loan officer review")
        st.info(payload.get("message", "Human review required."))
        applicant_info = payload.get("applicant", {})
        st.write(f"**Applicant:** {applicant_info.get('name','')} ({applicant_info.get('applicant_id','')})")
        st.write("**AI / rule recommendation:**", payload.get("recommendation", "ADDITIONAL_INFORMATION_REQUIRED"))
        if payload.get("missing_documents"):
            st.error("Missing documents: " + ", ".join(payload["missing_documents"]))
        if payload.get("risk_indicators"):
            st.warning("Risk indicators")
            for risk in payload["risk_indicators"]:
                st.write("• " + risk)
        financials = payload.get("financials", {})
        if financials:
            m1, m2, m3 = st.columns(3)
            m1.metric("Monthly EMI", f"₹{financials['monthly_emi']:,.2f}")
            m2.metric("FOIR", f"{financials['foir_percentage']:.2f}%")
            m3.metric("Mock annual rate", f"{financials['annual_interest_rate']:.2f}%")
        assessment = payload.get("ai_assessment", {})
        if assessment:
            with st.expander("Structured AI assessment"):
                st.json(assessment)
        with st.expander("Retrieved policy context"):
            for clause in payload.get("policy_context", []):
                st.write(clause)
        decision = st.selectbox("Final decision by human reviewer", ["APPROVE", "REJECT", "REQUEST_MORE_INFO"], key="human_decision")
        if st.button("Submit human decision", type="primary"):
            try:
                final = submit_human_decision(decision, st.session_state.pending_thread)
                record = {
                    "applicant_id": applicant_info.get("applicant_id", ""),
                    "name": applicant_info.get("name", ""),
                    "recommendation": payload.get("recommendation", "ADDITIONAL_INFORMATION_REQUIRED"),
                    "decision": decision,
                    "missing_documents": payload.get("missing_documents", []),
                    "risk_indicators": payload.get("risk_indicators", []),
                }
                st.session_state.review_history.append(record)
                st.session_state.pending_thread = None
                st.session_state.pending_result = None
                st.success(f"Human reviewer decision recorded: {decision}")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not resume human review: {exc}")

with tab2:
    st.subheader("Completed review history (current session)")
    if st.session_state.review_history:
        st.dataframe(st.session_state.review_history, use_container_width=True)
        st.download_button(
            "Download review history as JSON",
            data=json.dumps(st.session_state.review_history, indent=2),
            file_name="loan_review_history.json",
            mime="application/json",
        )
    else:
        st.info("Completed reviews will appear here.")
