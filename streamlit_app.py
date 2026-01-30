import streamlit as st
import os
import backend
import db
import time
import RouterAgent
import time
from datetime import datetime

st.set_page_config(page_title="ResumeCraft AI", layout="wide")

st.markdown("""
<style>

/* ===============================
   GLOBAL APP – DEEP SPACE
================================ */
.stApp {
    background: radial-gradient(circle at 20% 20%, #111827 0%, #020617 60%);
    color: #e5e7eb;
    font-family: 'Inter', sans-serif;
}

/* Global text fix */
html, body, p, span, div, label, li {
    color: #e5e7eb !important;
}

/* ===============================
   SIDEBAR – GLASS PANEL
================================ */
[data-testid="stSidebar"] {
    background: rgba(2, 6, 23, 0.85);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border-right: 1px solid rgba(255,255,255,0.05);
}

[data-testid="stSidebar"] * {
    color: #e5e7eb !important;
}

/* ===============================
   HEADERS – NEON LINEAR
================================ */
h1, h2, h3 {
    font-weight: 800;
    background: linear-gradient(90deg, #38bdf8, #818cf8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

/* ===============================
   BUTTONS – VERCEL CTA
================================ */
.stButton > button {
    background: linear-gradient(135deg, #111827, #020617);
    color: #e5e7eb !important;
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 10px;
    padding: 0.55rem 1.3rem;
    font-weight: 500;
    letter-spacing: 0.3px;
    box-shadow: inset 0 0 0 0 rgba(56,189,248,0.4);
    transition: all 0.25s ease;
}

.stButton > button:hover {
    border-color: #38bdf8;
    box-shadow: inset 0 0 0 1px #38bdf8,
                0 0 20px rgba(56,189,248,0.25);
    transform: translateY(-1px);
}

/* ===============================
   INPUTS – TERMINAL CLEAN
================================ */
input, textarea {
    background: rgba(2,6,23,0.9) !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    border-radius: 8px !important;
    padding: 10px !important;
    color: #e5e7eb !important;
}

input::placeholder,
textarea::placeholder {
    color: #9ca3af !important;
}

/* ===============================
   CHAT – FUTURISTIC BUBBLES
================================ */

/* USER */
[data-testid="stChatMessage"][aria-label="user"] {
    background: linear-gradient(135deg, #020617, #111827);
    border: 1px solid rgba(56,189,248,0.35);
    border-radius: 16px 16px 0 16px;
    padding: 14px;
    box-shadow: 0 0 25px rgba(56,189,248,0.15);
}

[data-testid="stChatMessage"][aria-label="user"] * {
    color: #e5e7eb !important;
}

/* ASSISTANT */
[data-testid="stChatMessage"][aria-label="assistant"] {
    background: rgba(17,24,39,0.95);
    border-radius: 16px 16px 16px 0;
    padding: 14px;
    border: 1px solid rgba(255,255,255,0.08);
    box-shadow: 0 0 18px rgba(129,140,248,0.15);
}

/* ===============================
   CHAT INPUT – COMMAND BAR
================================ */
[data-testid="stChatInput"] textarea {
    background: rgba(2,6,23,0.95) !important;
    border-radius: 22px !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
}

[data-testid="stChatInput"] button {
    color: #38bdf8 !important;
}

/* ===============================
   CODE – TERMINAL STYLE
================================ */
code {
    background: rgba(2,6,23,0.9) !important;
    color: #38bdf8 !important;
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 6px;
    padding: 3px 6px;
}

</style>
""", unsafe_allow_html=True)


# Session State Initialization
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = None

st.title("ResumeCraft AI 🚀")

# --- SIDEBAR: Session Management ---
with st.sidebar:
    st.header("🗂️ Sessions")
    
    if st.button("➕ New Chat", use_container_width=True):
        st.session_state.current_session_id = None
        st.rerun()

    st.markdown("---")
    st.subheader("History")
    sessions = db.get_all_sessions()
    
    for sess in sessions:
        # Layout for session button and delete button
        col1, col2 = st.columns([0.8, 0.2])
        label = sess["name"] if sess["name"] else f"Session {sess['created_at']}"
        
        with col1:
            if st.button(label, key=sess["id"], use_container_width=True):
                st.session_state.current_session_id = sess["id"]
                st.rerun()
        
        with col2:
            if st.button("🗑️", key=f"del_{sess['id']}", help="Delete Chat"):
                db.delete_session(sess["id"])
                # If deleted session was active, reset
                if st.session_state.current_session_id == sess["id"]:
                    st.session_state.current_session_id = None
                st.rerun()

# --- MAIN CONTENT ---

# If no session selected, show Setup Screen
if st.session_state.current_session_id is None:
    st.header("Start a New Session")
    
    resume_file = st.file_uploader("Upload Resume (TXT/PDF)", type=["txt", "pdf"])
    jd_text = st.text_area("Job Description", height=200, placeholder="Paste the job description here...")
    
    if st.button("Start Session", type="primary"):
        if resume_file and jd_text:
            with st.spinner("Initializing session..."):
                # Save files persistently
                resume_path = backend.save_uploaded_file(resume_file)
                jd_path = backend.save_text_as_file(jd_text, "jd.txt")
                
                # Create session name (Applicant Name - JD Role)
                try:
                    # Read content for name generation
                    # Note: backend.save* returns absolute path.
                    with open(resume_path, "r", encoding="utf-8", errors="ignore") as f:
                         res_txt_preview = f.read()
                    
                    session_name = RouterAgent.generate_session_name(res_txt_preview, jd_text)
                except Exception as e:
                    print(f"Session Name Error: {e}")
                    session_name = f"Resume Analysis - {datetime.now().strftime('%H:%M')}"
                
                # Save to DB
                session_id = db.create_session(session_name, resume_path, jd_path)
                st.session_state.current_session_id = session_id
                st.rerun()
        else:
            st.warning("Please upload a resume and provide a job description.")

# Active Session View
else:
    # Load session data
    session_data = db.get_session(st.session_state.current_session_id)
    if not session_data:
        st.error("Session not found.")
        st.stop()
        
    st.success(f"Session Active: {session_data['name']}")
    
    # Display Chat History
    messages = db.get_messages(st.session_state.current_session_id)
    for msg in messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
    # Action Buttons (Shortcuts)
    col1, col2, col3, col4, col5 = st.columns(5)
    action_query = None
    
    with col1:
        if st.button("Rate my Resume"):
            action_query = "How well does my resume fit this job?"
    with col2:
        if st.button("📝 Rewrite Resume"):
            action_query = "Rewrite my resume for this role"
    with col3:
        if st.button("⚠️ Find Skill Gaps"):
            action_query = "What skills am I missing?"
    with col4:
        if st.button("💬 HR Questions"):
            action_query = "Generate HR interview questions"
    with col5:
        if st.button("⚙️ Tech Questions"):
            action_query = "Generate technical interview questions"

    # Chat Input
    user_input = st.chat_input("Ask about your resume...")

    # Determine what to process
    final_query = action_query if action_query else user_input

    if final_query:
        # Add User Message to UI and DB
        with st.chat_message("user"):
            st.markdown(final_query)
        db.add_message(st.session_state.current_session_id, "user", final_query)

        # Process Response
        with st.chat_message("assistant"):
            # Stream the response
            full_response = st.write_stream(
                backend.process_query_stream(
                    session_data["resume_path"], 
                    session_data["jd_path"], 
                    final_query,
                    chat_history=messages
                )
            )
            
        # Save Assistant Message to DB (after streaming completes)
        # Note: st.write_stream returns the full string
        if full_response:
             db.add_message(st.session_state.current_session_id, "assistant", full_response)
        
        st.rerun() # Rerun to update history properly if needed? Actually write_stream handles display. 
                   # Rerun might duplicate if not careful. 
                   # St.chat_input handles rerun on submit usually, but button clicks triggers rerun.
                   # If button clicked, script reruns, enters 'if final_query', renders, then finishes.
                   # Next interaction continues. 
                   # We don't need explicit rerun here unless we want to lock UI.


