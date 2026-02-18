import streamlit as st

from sec_fetch import fetch_and_save
from rag_store import index_document, retrieve
from agent import run_agent, format_evidence
from audit import extract_claims, audit_claims

st.set_page_config(page_title="SEC AI Agent", layout="wide")
st.title("SEC-Grounded Equity Research Agent (Local + Free + Open Source)")

ticker = st.text_input("Ticker (e.g., AAPL, MSFT, NVDA)", value="AAPL").strip().upper()
prefer_form = st.selectbox("Prefer filing type", ["10-K", "10-Q"], index=0)
k = st.slider("Evidence chunks (k)", min_value=3, max_value=10, value=5)

if st.button("1) Fetch Filing + Index"):
    with st.spinner("Downloading SEC filing and indexing into vector DB..."):
        path = fetch_and_save(ticker, prefer_form=prefer_form, out_dir="data")
        collection = index_document(path, db_path="chroma_db")
    st.session_state["collection"] = collection
    st.success(f"Indexed: {path}")

collection = st.session_state.get("collection")
if not collection:
    st.info("Click **Fetch Filing + Index** first.")
    st.stop()

st.caption(f"Using collection: {collection}")

if st.button("2) Generate Report"):
    with st.spinner("Generating report..."):
        q_fin = f"Summarize the most important financial performance highlights and trends for {ticker} from this filing."
        hits_fin = retrieve(collection, q_fin, db_path="chroma_db", k=k)
        fin = run_agent("Financials Agent", q_fin, hits_fin)

        q_risk = f"Extract and summarize the most important risk factors and uncertainties for {ticker} from this filing."
        hits_risk = retrieve(collection, q_risk, db_path="chroma_db", k=k)
        risk = run_agent("Risk Agent", q_risk, hits_risk)

        combined_hits = hits_fin + hits_risk
        q_committee = (
            f"Write an investment-committee style summary for {ticker}: business snapshot, key positives, key risks, "
            f"and a cautious conclusion. Use ONLY evidence."
        )
        committee = run_agent("Investment Committee Agent", q_committee, combined_hits)

        st.session_state["fin"] = fin
        st.session_state["risk"] = risk
        st.session_state["committee"] = committee
        st.session_state["evidence"] = format_evidence(combined_hits)

    st.success("Report generated.")

if "committee" not in st.session_state:
    st.info("Click **Generate Report** to create outputs.")
    st.stop()

tab1, tab2, tab3, tab4 = st.tabs(["Financials", "Risks", "Committee", "Evidence + Audit"])

with tab1:
    st.markdown(st.session_state["fin"])

with tab2:
    st.markdown(st.session_state["risk"])

with tab3:
    st.markdown(st.session_state["committee"])

with tab4:
    st.subheader("Evidence Used")
    st.text(st.session_state["evidence"])

    if st.button("3) Run Audit"):
        with st.spinner("Auditing claim support..."):
            full_report = (
                "FINANCIALS:\n" + st.session_state["fin"] +
                "\n\nRISKS:\n" + st.session_state["risk"] +
                "\n\nCOMMITTEE:\n" + st.session_state["committee"]
            )
            claims = extract_claims(full_report)
            results = audit_claims(claims, st.session_state["evidence"])

        supported_count = sum(1 for r in results if r["supported"] is True)
        total = len(results)
        st.metric("Supported claims", f"{supported_count}/{total}")
        st.dataframe(results, use_container_width=True)
