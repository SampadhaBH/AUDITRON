import streamlit as st
from auditron.core import audit_pdf_file, render_html_report

st.set_page_config(page_title="Auditron - AI Model Audit", layout="wide")

st.title("🧠 Auditron - Model Audit Dashboard")

uploaded_file = st.file_uploader("📄 Upload a PDF to Audit", type=["pdf"])

if uploaded_file is not None:
    with open("uploaded.pdf", "wb") as f:
        f.write(uploaded_file.read())

    st.info("Analyzing your document... Please wait ⏳")
    try:
        results = audit_pdf_file("uploaded.pdf")
        html_path = render_html_report(results)

        st.success("✅ Audit completed successfully!")
        st.components.v1.html(open(html_path).read(), height=800, scrolling=True)
    except Exception as e:
        st.error(f"Error running audit: {e}")
else:
    st.markdown("### 👆 Please upload a PDF to get started.")
