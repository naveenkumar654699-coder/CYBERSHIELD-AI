import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re

from database import init_db, save_analysis, get_recent_analyses, save_complaints, search_related
from analyzer import analyze_url, extract_indicators, analyze_complaint
from reports import create_pdf_report

BASE = Path(__file__).parent
EVIDENCE_DIR = BASE / "evidence"
REPORT_DIR = BASE / "reports"
UPLOAD_DIR = BASE / "uploads"
for p in (EVIDENCE_DIR, REPORT_DIR, UPLOAD_DIR):
    p.mkdir(exist_ok=True)

st.set_page_config(page_title="CYBERSHIELD AI", page_icon="🛡️", layout="wide")
init_db()

st.markdown("""
<style>
.main {background-color:#0b1220}
.block-container {padding-top:1.5rem; max-width:1400px}
[data-testid="stMetric"] {background:#142238; padding:15px; border-radius:12px; border:1px solid #263c59}
div[data-testid="stSidebar"] {background:#101b2d}
.small-note {color:#9fb2ca;font-size:0.85rem}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("🛡️ CYBERSHIELD AI")
    st.caption("Cybercrime Intelligence & Digital Evidence")
    page = st.radio("NAVIGATION", [
        "Dashboard", "URL Intelligence Scanner", "Complaint Analyzer",
        "Evidence Vault", "Investigation Reports", "About & Limitations"
    ])
    st.divider()
    st.caption("LOCAL MODE • SQLite • No cloud upload")

st.title("🛡️ CYBERSHIELD AI")
st.caption("Agentic-style cybercrime intelligence prototype | Local-first investigation support")
st.warning("Prototype only: AI/rule-based indicators are leads, not proof of crime. Human verification is required.")

if page == "Dashboard":
    recent = get_recent_analyses(1000)
    total = len(recent)
    high = sum(1 for x in recent if x["risk_level"] in ("High", "Critical"))
    complaints = 0
    try:
        complaints = len(pd.read_csv(BASE / "data" / "complaints.csv"))
    except Exception:
        pass
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("URL analyses", total)
    c2.metric("High / Critical leads", high)
    c3.metric("Sample complaints", complaints)
    c4.metric("Deployment", "LOCAL")
    st.subheader("Recent URL assessments")
    if recent:
        df = pd.DataFrame(recent)
        st.dataframe(df[["created_at","url","risk_score","risk_level","review_status"]], use_container_width=True, hide_index=True)
    else:
        st.info("No scans yet. Open URL Intelligence Scanner and analyse a test URL.")
    st.subheader("Investigation workflow")
    st.markdown("**Input → Indicator extraction → Local intelligence correlation → Explainable risk assessment → Human review → Evidence/report**")
    st.caption("All records are stored in the project folder on this computer.")

elif page == "URL Intelligence Scanner":
    st.subheader("URL Intelligence Scanner")
    st.write("Analyse URL structure and compare it with the local sample intelligence list. This mode does not visit the website.")
    url = st.text_input("Website URL", placeholder="https://example.com")
    context = st.text_area("Optional complaint/context text", placeholder="Paste a complaint description or observed message...")
    if st.button("Analyse URL", type="primary"):
        result = analyze_url(url, context)
        if result.get("error"):
            st.error(result["error"])
        else:
            save_analysis(result)
            st.session_state["last_result"] = result
            st.success("Assessment completed and saved locally.")
    result = st.session_state.get("last_result")
    if result:
        a,b,c = st.columns(3)
        a.metric("Risk score", f'{result["risk_score"]}/100')
        b.metric("Risk level", result["risk_level"])
        c.metric("Red flags", len(result["flags"]))
        st.progress(result["risk_score"]/100)
        st.markdown("#### Assessment explanation")
        if result["flags"]:
            for flag in result["flags"]:
                st.write(f"⚠️ **{flag['name']}** — {flag['reason']} (+{flag['points']})")
        else:
            st.success("No configured URL-structure red flags detected. This does not establish that the site is safe.")
        st.markdown("#### Extracted indicators")
        st.json(result["indicators"])
        st.caption(f'Assessment ID: {result["assessment_id"]} | {result["created_at"]}')
        status = st.selectbox("Human verification", ["Pending", "Confirmed for further examination", "Rejected / False positive"], key="review_"+result["assessment_id"])
        remarks = st.text_area("Reviewer remarks", key="remarks_"+result["assessment_id"])
        if st.button("Generate PDF report"):
            path = create_pdf_report(result, status, remarks, REPORT_DIR)
            st.success(f"Report created: {path.name}")
            st.download_button("Download PDF", path.read_bytes(), file_name=path.name, mime="application/pdf")

elif page == "Complaint Analyzer":
    st.subheader("Complaint Data Analyzer")
    st.write("Upload a CSV with a column named `complaint_text` or `description`. Use synthetic/demo data only.")
    sample_path = BASE / "data" / "complaints.csv"
    if sample_path.exists():
        st.download_button("Download sample complaint CSV", sample_path.read_bytes(), "sample_complaints.csv", "text/csv")
    uploaded = st.file_uploader("Upload complaint CSV", type=["csv"])
    if uploaded:
        try:
            df = pd.read_csv(uploaded)
            st.dataframe(df.head(20), use_container_width=True)
            text_col = next((c for c in ["complaint_text","description","narrative","complaint"] if c in df.columns), None)
            if not text_col:
                st.error("CSV needs a complaint_text or description column.")
            elif st.button("Extract indicators and save locally", type="primary"):
                rows = []
                for i, row in df.iterrows():
                    text = str(row[text_col])
                    indicators = extract_indicators(text)
                    rows.append({"row_number": int(i)+1, "indicators": indicators, "summary": text[:250]})
                save_complaints(rows)
                st.session_state["complaint_results"] = rows
                st.success(f"Processed {len(rows)} complaint rows.")
        except Exception as e:
            st.error(f"Could not read CSV: {e}")
    if st.session_state.get("complaint_results"):
        st.markdown("#### Extracted intelligence")
        st.json(st.session_state["complaint_results"])
        st.caption("Identifiers are extracted as leads. They are not verified identities.")

elif page == "Evidence Vault":
    st.subheader("Digital Evidence Vault")
    st.write("Attach files that you are authorised to preserve. The original file is stored locally and SHA-256 is calculated.")
    case_id = st.text_input("Case reference", value="DEMO-CASE-001")
    uploaded = st.file_uploader("Evidence file", type=None)
    description = st.text_input("Evidence description")
    if uploaded and st.button("Preserve evidence locally", type="primary"):
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", uploaded.name)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = EVIDENCE_DIR / f"{stamp}_{safe_name}"
        data = uploaded.getvalue()
        target.write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        record = {
            "case_id": case_id, "filename": target.name, "description": description,
            "sha256": digest, "size_bytes": len(data),
            "captured_at": datetime.now(timezone.utc).isoformat()
        }
        with open(EVIDENCE_DIR / "evidence_index.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        st.success("Evidence saved locally.")
        st.code(digest, language="text")
    index = EVIDENCE_DIR / "evidence_index.jsonl"
    if index.exists():
        records = [json.loads(x) for x in index.read_text(encoding="utf-8").splitlines() if x.strip()]
        if records:
            st.markdown("#### Stored evidence")
            st.dataframe(pd.DataFrame(records), use_container_width=True, hide_index=True)

elif page == "Investigation Reports":
    st.subheader("Investigation Reports")
    reports = sorted(REPORT_DIR.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not reports:
        st.info("No reports generated yet. Analyse a URL and generate its PDF report.")
    for p in reports:
        st.download_button(f"Download {p.name}", p.read_bytes(), p.name, mime="application/pdf", key=p.name)
    recent = get_recent_analyses(500)
    if recent:
        st.download_button("Export URL assessments as CSV",
            pd.DataFrame(recent).to_csv(index=False).encode("utf-8"),
            "cybershield_assessments.csv", "text/csv")

else:
    st.subheader("About CYBERSHIELD AI")
    st.markdown("""
**Purpose:** A local-first prototype for cybercrime website intelligence triage and digital evidence handling.

**Current working features**
- URL structure checks and explainable rule-based risk score.
- Complaint CSV indicator extraction (URL, email, phone, UPI-like identifiers).
- Local SQLite assessment history.
- Evidence file preservation with SHA-256 digest.
- PDF and CSV exports.

**Not currently implemented**
- Live DNS/IP/SSL/WHOIS lookups.
- Real-time blacklist feeds.
- Live website crawling or screenshot capture.
- Biometric fingerprint identification or police FEDS ID integration.
- Official police system integration.
- Autonomous enforcement or takedown actions.

**Safety and accuracy**
- Use only synthetic data, owned test domains, or websites you are authorised to assess.
- Do not submit credentials, OTPs, payment data, or personal information to websites.
- A risk score is a triage indicator, not a finding of guilt.
- A SHA-256 hash helps detect file changes; it does not prove who created the file or when it was originally created.
- Human review is mandatory before any operational decision.
""")
st.caption("CYBERSHIELD AI • Student hackathon prototype • Local storage")
