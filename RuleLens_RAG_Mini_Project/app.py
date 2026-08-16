import os
import streamlit as st
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

from src.rag_pipeline import RuleLensPipeline

# Page Configuration
st.set_page_config(
    page_title="RuleLens — Intelligent Policy & Rule Explainer",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Premium Design & Visual Polish
st.markdown("""
<style>
    /* Dark / Glassmorphism Theme Overrides */
    .stApp {
        background-color: #0e1117;
        color: #e0e6ed;
    }

    .main-header {
        font-family: 'Inter', sans-serif;
        font-weight: 800;
        font-size: 2.8rem;
        background: linear-gradient(135deg, #38ef7d 0%, #11998e 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }

    .sub-header {
        font-size: 1.1rem;
        color: #94a3b8;
        margin-bottom: 1.5rem;
    }

    /* Rule Impact Badges */
    .impact-badge {
        display: inline-block;
        padding: 0.4rem 1.0rem;
        font-size: 0.95rem;
        font-weight: 700;
        border-radius: 20px;
        margin-top: 0.5rem;
        margin-bottom: 1.0rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    .impact-allowed {
        background-color: rgba(34, 197, 94, 0.15);
        color: #4ade80;
        border: 1px solid #22c55e;
    }

    .impact-conditions {
        background-color: rgba(234, 179, 8, 0.15);
        color: #facc15;
        border: 1px solid #eab308;
    }

    .impact-not-allowed {
        background-color: rgba(239, 68, 68, 0.15);
        color: #f87171;
        border: 1px solid #ef4444;
    }

    .impact-info {
        background-color: rgba(59, 130, 246, 0.15);
        color: #60a5fa;
        border: 1px solid #3b82f6;
    }

    .impact-unknown {
        background-color: rgba(148, 163, 184, 0.15);
        color: #cbd5e1;
        border: 1px solid #94a3b8;
    }

    /* Card styling */
    .result-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
    }

    .evidence-card {
        background: #0f172a;
        border-left: 4px solid #3b82f6;
        border-radius: 6px;
        padding: 1rem;
        margin-bottom: 0.8rem;
    }

    .evidence-meta {
        font-size: 0.85rem;
        font-weight: 600;
        color: #38bdf8;
        margin-bottom: 0.4rem;
    }

    .evidence-text {
        font-size: 0.92rem;
        color: #cbd5e1;
        font-style: italic;
    }

    /* Buttons */
    .stButton>button {
        border-radius: 8px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


# Initialize Session State
if "pipeline" not in st.session_state:
    try:
        st.session_state.pipeline = RuleLensPipeline()
        st.session_state.init_error = None
    except Exception as e:
        st.session_state.pipeline = None
        st.session_state.init_error = str(e)

if "last_query" not in st.session_state:
    st.session_state.last_query = ""

if "last_result" not in st.session_state:
    st.session_state.last_result = None


# Helper to get badge HTML
def get_impact_badge_html(impact_type: str) -> str:
    impact_map = {
        "Allowed": ("Allowed", "impact-allowed"),
        "Allowed with Conditions": ("Allowed with Conditions", "impact-conditions"),
        "Not Allowed": ("Not Allowed", "impact-not-allowed"),
        "Information Only": ("Information Only", "impact-info"),
        "Not Enough Information": ("Not Enough Information", "impact-unknown")
    }
    label, css_class = impact_map.get(impact_type, (impact_type, "impact-unknown"))
    return f'<div class="impact-badge {css_class}">{label}</div>'


# Header Section
st.markdown('<div class="main-header">RuleLens — Intelligent Policy & Rule Explainer</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Understand rules. Find evidence. Make informed decisions.</div>', unsafe_allow_html=True)

# Check API Key Initialization Error
if st.session_state.init_error:
    st.error(f"⚠️ Initialization Error: {st.session_state.init_error}")
    st.info("💡 Please create a `.env` file in the project root containing: `GEMINI_API_KEY=your_actual_key`")
    st.stop()


# SIDEBAR
with st.sidebar:
    st.header("📄 Knowledge Base")
    st.caption("Upload policy rulebooks, guidelines, or regulations.")

    uploaded_files = st.file_uploader(
        "Upload PDF or TXT documents",
        type=["pdf", "txt"],
        accept_multiple_files=True
    )

    col1, col2 = st.columns(2)
    with col1:
        process_btn = st.button("⚡ Process Docs", use_container_width=True)
    with col2:
        load_sample_btn = st.button("🚀 Load Sample", use_container_width=True)

    if process_btn:
        if not uploaded_files:
            st.warning("Please select at least one PDF or TXT file.")
        else:
            with st.spinner("Extracting text, chunking, & generating vector embeddings..."):
                file_payloads = []
                for uf in uploaded_files:
                    file_bytes = uf.read()
                    file_type = "pdf" if uf.name.lower().endswith(".pdf") else "txt"
                    file_payloads.append({
                        "name": uf.name,
                        "content": file_bytes,
                        "type": file_type
                    })

                res = st.session_state.pipeline.process_and_index_files(file_payloads)
                if res["status"] == "success":
                    st.success(f"Indexed {res['added_chunks']} chunks from {len(res['documents'])} document(s)!")
                else:
                    st.error(res["message"])

    if load_sample_btn:
        sample_path = "sample_hackathon_rules.txt"
        if os.path.exists(sample_path):
            with open(sample_path, "r", encoding="utf-8") as f:
                sample_content = f.read()

            with st.spinner("Indexing sample hackathon rulebook into ChromaDB..."):
                res = st.session_state.pipeline.process_and_index_files([{
                    "name": "sample_hackathon_rules.txt",
                    "content": sample_content,
                    "type": "txt"
                }])
                if res["status"] == "success":
                    st.success(f"Sample loaded! Indexed {res['added_chunks']} chunks into ChromaDB.")
                else:
                    st.error(res["message"])
        else:
            st.error("Sample document `sample_hackathon_rules.txt` not found.")

    st.markdown("---")
    st.subheader("📊 Document Status")
    stats = st.session_state.pipeline.vector_store.get_stats()
    st.metric("Total Indexed Chunks", stats["total_chunks"])
    st.metric("Total Documents", stats["document_count"])

    if stats["document_names"]:
        st.caption("Active Documents:")
        for doc_name in stats["document_names"]:
            st.markdown(f"- 📄 `{doc_name}`")

    st.markdown("---")
    if st.button("🗑️ Clear Knowledge Base", use_container_width=True):
        st.session_state.pipeline.clear_knowledge_base()
        st.session_state.last_result = None
        st.success("Knowledge base cleared!")
        st.rerun()

    st.markdown("---")
    st.caption("RuleLens v1.0 • Powered by RAG, ChromaDB & Gemini API")


# MAIN AREA
st.subheader("❓ Ask a Question")
st.write("RuleLens retrieves exact document clauses and provides a grounded explanation with cited evidence.")

# Preset Question Buttons for Instant Testing
st.markdown("**Sample Questions for Quick Demo:**")
pill_cols = st.columns(4)
sample_queries = [
    "Can I submit code written before the hackathon?",
    "Are external APIs allowed in projects?",
    "What is the maximum allowed team size?",
    "What happens if I submit after the deadline?",
    "Can I use AI coding tools like Copilot?",
    "What causes immediate disqualification?",
    "Who owns the project intellectual property?",
    "What is the cash prize for the first place winner?"  # Missing info test
]

query_to_submit = None

for idx, q in enumerate(sample_queries):
    col = pill_cols[idx % 4]
    if col.button(q, key=f"pill_{idx}", use_container_width=True):
        query_to_submit = q

user_input = st.text_input(
    "Enter your question about the uploaded rules/policies:",
    value=query_to_submit if query_to_submit else "",
    placeholder="e.g., Can I use third-party APIs or AI tools in my project?"
)

ask_btn = st.button("🔍 Explainer & Check Rule Impact", type="primary")

if ask_btn or query_to_submit:
    target_query = query_to_submit if query_to_submit else user_input
    if not target_query.strip():
        st.warning("Please enter a question or click a sample query button.")
    else:
        with st.spinner("Retrieving document chunks from ChromaDB & generating grounded explanation..."):
            result = st.session_state.pipeline.query(target_query)
            st.session_state.last_result = result
            st.session_state.last_query = target_query

# DISPLAY RESULTS
if st.session_state.last_result:
    res = st.session_state.last_result

    st.markdown("---")
    st.markdown(f"### 💡 Rule Lens Answer")
    st.caption(f"**Question:** {st.session_state.last_query}")

    st.markdown(get_impact_badge_html(res["rule_impact"]), unsafe_allow_html=True)

    st.markdown(f"""
    <div class="result-card">
        <h4 style="margin-top:0; color:#38bdf8;">Explanation:</h4>
        <p style="font-size:1.1rem; line-height:1.6; color:#f1f5f9;">{res['answer']}</p>
        <hr style="border-color:#334155; margin:1rem 0;">
        <p style="font-size:0.95rem; color:#94a3b8;"><strong>Reasoning:</strong> {res['reasoning']}</p>
    </div>
    """, unsafe_allow_html=True)

    # EVIDENCE SECTION
    st.markdown("### 📚 Source Evidence")
    if res["evidence"]:
        st.caption("Exact chunks retrieved from ChromaDB vector search used to ground this answer:")
        for idx, item in enumerate(res["evidence"], start=1):
            st.markdown(f"""
            <div class="evidence-card">
                <div class="evidence-meta">
                    📌 Evidence #{idx} — Document: <code>{item['document_name']}</code> | Page: {item['page_number']} | Similarity Score: {item.get('similarity_score', 'N/A')}
                </div>
                <div class="evidence-text">"{item['text']}"</div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No evidence chunks retrieved.")

    # RAG DEBUG VIEW EXPANDER
    st.markdown("---")
    with st.expander("🔍 View RAG Pipeline (Debug & Grounding Verification)"):
        st.markdown("#### RAG Architecture Execution Flow")
        st.markdown("**1. User Query:**")
        st.code(res["debug_info"].get("question", st.session_state.last_query))

        st.markdown("**2. Retrieved Chunks from ChromaDB:**")
        st.json(res["debug_info"].get("retrieved_chunks", []))

        st.markdown("**3. Prompt Sent to Gemini LLM:**")
        st.text_area("Full Grounded Prompt", value=res["debug_info"].get("prompt_sent", ""), height=200)

        st.markdown("**4. Raw Gemini LLM Output:**")
        st.code(res["debug_info"].get("raw_response", ""))
