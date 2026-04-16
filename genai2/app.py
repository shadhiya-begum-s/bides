import os
import streamlit as st
from dotenv import load_dotenv
from datetime import date

from ingest import ingest_file
from chunking import chunk_text
import retriever
from generator import generate_answer
import utils
import db

import pandas as pd
from collections import Counter
import matplotlib.pyplot as plt


# ================= ENV =================
load_dotenv()
db.init_db()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploaded_docs")
TOP_K_DEFAULT = int(os.getenv("TOP_K_RESULTS", 5))
CONFIDENCE_DEFAULT = float(os.getenv("CONFIDENCE_THRESHOLD", 0.15))

os.makedirs(UPLOAD_DIR, exist_ok=True)

st.set_page_config(page_title="GenAI Productivity Platform", layout="wide")

# ================= LOGIN =================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:

    col1, col2, col3 = st.columns([2,2,2])

    with col2:

        st.image("assets/brillersys.png", width=150)

        with st.form("login_form"):

            user = st.text_input("Username")
            pwd = st.text_input("Password", type="password")

            login = st.form_submit_button("Login")

            if login:

                if user == "admin" and pwd == "admin123":
                    st.session_state.logged_in = True
                    st.session_state.username = user
                    st.rerun()
                else:
                    st.error("Invalid login")

    st.stop()
# ================= SESSION =================
if "page" not in st.session_state:
    st.session_state.page = "home"

if "chat" not in st.session_state:
    st.session_state.chat = db.load_chat()

if "docs" not in st.session_state:
    st.session_state.docs = []

if "todos" not in st.session_state:
    st.session_state.todos = []

if "notes" not in st.session_state:
    st.session_state.notes = []

# ================= LOAD DOCS =================
for f in os.listdir(UPLOAD_DIR):
    path = os.path.join(UPLOAD_DIR, f)
    if os.path.isfile(path) and f not in [d["name"] for d in st.session_state.docs]:
        st.session_state.docs.append(ingest_file(path, from_disk=True))

# =================================================
# ================= HOME PAGE =====================
# =================================================

if st.session_state.page == "home":

    username = st.session_state.get("username", "User")

    # ---------- Background + Styles ----------
    st.markdown(
        f"""
        <style>
        /* Full page background color */
        .stApp {{
            background-color: #f0f2f6;  /* Light neutral color */
        }}

        /* Make inner Streamlit containers transparent */
        .css-18e3th9, .css-1v3fvcr, .css-1d391kg {{
            background-color: transparent;
        }}

        /* Title and subtitle */
        .home-title {{
            text-align: center;
            font-size: 42px;
            font-weight: 700;
            color: #000000;
            margin-top: 20px;
        }}
        .home-subtitle {{
            text-align: center;
            font-size: 22px;
            color: #000000;
            margin-bottom: 40px;
        }}

        /* Buttons */
        .stButton>button {{
            padding: 15px 30px;
            font-size: 18px;
            font-weight: 600;
            border-radius: 12px;
            background: #4B7BE5;
            color: #ffffff;
            border: none;
            cursor: pointer;
            margin: 5px;
            transition: 0.3s;
        }}
        .stButton>button:hover {{
            background: #2e5abf;
            color: #ffffff;
            transform: scale(1.05);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    # ---------- Logo centered ----------
    col1, col2, col3 = st.columns([1.5,1.5,1])
    with col2:
        st.image("assets/brillersys.png", width=180)  # Works for local file

    # ---------- Title & Subtitle ----------
    st.markdown(f'<div class="home-title">Brillersys GenAI Productivity Platform</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="home-subtitle">Welcome <b>{username}</b> 👋</div>', unsafe_allow_html=True)

    # ---------- Buttons ----------
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("📋 Todo Manager"):
            st.session_state.page = "todo"
    with col2:
        if st.button("📄 Intelligent Document"):
            st.session_state.page = "doc"
    with col3:
        if st.button("✍ AI Content Generator"):
            st.session_state.page = "content"

    col4, col5, col6 = st.columns(3)
    with col4:
        if st.button("📝 Notes"):
            st.session_state.page = "notes"
    with col5:
        if st.button("🔔 Notifications"):
            st.session_state.page = "notify"
    with col6:
        if st.button("🤖 AI Chatbot"):
            st.session_state.page = "chatbot"

# =================================================
# ================= TODO PAGE =====================
# =================================================

elif st.session_state.page == "todo":

    if st.button("⬅ Go to Home"):
        st.session_state.page = "home"

    st.header("Todo List")

    task = st.text_input("Task")
    deadline = st.date_input("Deadline")

    if st.button("Add Task"):

        if task.strip():

            db.save_todo(task, deadline)

            st.success("Task added")

    # Load tasks from database
    todos = db.load_todos()

    st.subheader("Your Tasks")

    for t in todos:
        st.write(f"{t['task']} — {t['deadline']}")
# =================================================
# ================= NOTES =========================
# =================================================

elif st.session_state.page == "notes":

    if st.button("⬅ Go to Home"):
        st.session_state.page = "home"

    st.header("Notes")

    note = st.text_area("Write Note")

    if st.button("Save Note"):

        if note.strip():

            db.save_note(note)

            st.success("Note saved")

    # Load notes from database
    notes = db.load_notes()

    st.subheader("Saved Notes")

    for n in notes:
        st.write(n["note"])
# =================================================
# ================= NOTIFICATION ==================
# =================================================

elif st.session_state.page == "notify":

    if st.button("⬅ Go to Home"):
        st.session_state.page = "home"

    st.header("Notifications")

    today = date.today()

    todos = db.load_todos()

    for t in todos:

        deadline = t["deadline"]

        if deadline <= today:
            st.error(f"{t['task']} deadline reached")

        elif (deadline - today).days <= 2:
            st.warning(f"{t['task']} deadline soon")

# =================================================
# ================= AI CONTENT ====================
# =================================================

elif st.session_state.page == "content":

    if st.button("⬅ Go to Home"):
        st.session_state.page = "home"

    st.header("AI Content Generator")

    topic = st.text_input("Topic")

    if st.button("Generate"):

        if topic.strip():

            prompt = f"Write an article about {topic}"

            answer, _ = generate_answer(prompt, [])

            # Save to database
            db.save_content(topic, answer)

            st.write(answer)

    st.subheader("Generated Content History")

    contents = db.load_content()

    for c in contents:
        st.write(f"Topic: {c['topic']}")
        st.write(c["content"])
        st.markdown("---")

# =================================================
# ================= CHATBOT =======================
# =================================================

elif st.session_state.page == "chatbot":

    if st.button("⬅ Go to Home"):
        st.session_state.page = "home"

    st.header("AI Chatbot")

    q = st.text_input("Ask anything")

    if st.button("Ask"):

        if q.strip():

            answer, _ = generate_answer(q, [])

            # Save to database
            db.save_chatbot(q, answer)

            st.write(answer)

    st.subheader("Chat History")

    history = db.load_chatbot()

    for h in history:

        st.write(f"Q: {h['question']}")
        st.write(f"A: {h['answer']}")
        st.markdown("---")
# =================================================
# ========== INTELLIGENT DOCUMENT SYSTEM ==========
# =================================================

elif st.session_state.page == "doc":

    if st.button("⬅ Go to Home"):
        st.session_state.page = "home"

    st.title("🤖 Intelligent Document Q&A — FAISS RAG System")
    st.caption("Upload documents, ask questions, get cited answers.")

    st.sidebar.title("📌 Navigation")
    page = st.sidebar.radio(
        "Go to:",
        ["Chat", "Documents", "Monitoring & Analytics", "Chat History"]
    )

    # =================================================
    # ======================= CHAT ====================
    # =================================================
    if page == "Chat":

        st.header("💬 Ask a question")
        question = st.text_input("Your question")

        col1, col2 = st.columns(2)

        with col1:
            top_k = st.slider("Top-K retrieval", 1, 10, TOP_K_DEFAULT)

        with col2:
            conf_thresh = st.slider(
                "Confidence threshold", 0.0, 1.0, CONFIDENCE_DEFAULT
            )

        if st.button("Get Answer"):

            if not GROQ_API_KEY:
                st.error("❌ GROQ_API_KEY missing")

            elif not question.strip():
                st.warning("Enter a question")

            elif not st.session_state.docs:
                st.warning("Upload documents first.")

            else:

                with st.spinner("Retrieving..."):
                    results = retriever.retrieve(question, top_k)

                answer, is_generated = generate_answer(question, results)

                refs = []

                if results and not is_generated:
                    refs = [f"Ref: {utils.format_reference(meta)}" for meta, _, _ in results]
                else:
                    answer += "\n\n(Generated — not in documents)"

                confidence = 0.0
                if results:
                    confidence = max(score for _, score, _ in results)

                confidence_percent = round(confidence * 100, 2)

                chat_entry = {
                    "question": question,
                    "answer": answer,
                    "refs": refs,
                    "confidence": confidence_percent,
                    "rating": None,
                    "comment": None
                }

                st.session_state.chat.append(chat_entry)
                db.save_chat(question, answer, refs, confidence_percent)

        # -------- Latest Answer --------
        if st.session_state.chat:

            st.markdown("---")
            st.subheader("📝 Latest Response")

            last = st.session_state.chat[-1]

            st.write(f"**Q:** {last['question']}")
            st.write(f"**A:** {last['answer']}")

            st.metric("Confidence", f"{last.get('confidence', 0)}%")

            for r in last["refs"]:
                st.write(r)

            if last.get("rating") is None:

                with st.form("feedback_form"):

                    rating = st.slider("Rate this answer (1–5)", 1, 5, 3)
                    comment = st.text_input("Comment (optional)")

                    submit = st.form_submit_button("Submit Feedback")

                    if submit:
                        last["rating"] = rating
                        last["comment"] = comment

                        db.save_feedback(
                            last["question"],
                            last["answer"],
                            rating,
                            comment
                        )

                        st.success("✅ Feedback submitted successfully")

    # =================================================
    # ================= DOCUMENTS =====================
    # =================================================
    elif page == "Documents":

        st.header("📂 Document Management")

        files = st.file_uploader(
            "Upload PDF / DOCX / TXT / MD / HTML",
            type=["pdf", "docx", "txt", "md", "html", "htm"],
            accept_multiple_files=True
        )

        if files:

            new_docs = []

            for f in files:

                path = os.path.join(UPLOAD_DIR, f.name)

                if os.path.exists(path):
                    st.warning(f"Already uploaded: {f.name}")
                    continue

                with open(path, "wb") as out:
                    out.write(f.getbuffer())

                doc = ingest_file(path, from_disk=True)

                st.session_state.docs.append(doc)
                new_docs.append(doc)

            if new_docs:
                retriever.index_document_chunks(new_docs, chunk_text)
                st.success("Documents indexed")

        st.subheader("Uploaded Documents")

        for d in st.session_state.docs:
            st.write(d["name"])

        if st.button("🔄 Reset Docs & Chat"):

            st.session_state.docs = []
            st.session_state.chat = []

            retriever.reset_store()
            db.clear_chat()

            for f in os.listdir(UPLOAD_DIR):
                os.remove(os.path.join(UPLOAD_DIR, f))

            st.success("Reset completed")

    # =================================================
    # ============= MONITORING & ANALYTICS ============
    # =================================================
      # =================================================
    # ============= MONITORING & ANALYTICS ============
    # =================================================
    elif page == "Monitoring & Analytics":

        st.header("📊 Monitoring & Analytics")

        chats = db.load_chat()
        feedback = db.load_feedback()

        # ---------- System ----------
        st.subheader("System Metrics")
        st.metric("Documents Uploaded", len(os.listdir(UPLOAD_DIR)))
        st.metric("Total Queries", len(chats))

        # ---------- Top Questions ----------
        st.subheader("Top 10 Frequently Asked Questions")

        questions = [c["question"] for c in chats]
        top_q = Counter(questions).most_common(10)

        if top_q:
            df = pd.DataFrame(top_q, columns=["Question", "Count"])
            st.dataframe(df)
        else:
            st.info("No questions yet")

        # ---------- Document Analytics ----------
        st.subheader("Document Analytics")

        refs = []
        for c in chats:
            for r in c.get("refs", []):
                if "Ref:" in r:
                    refs.append(r.replace("Ref: ", "").split(" — ")[0])

        if refs:
            df_docs = pd.DataFrame(
                Counter(refs).items(),
                columns=["Document", "References"]
            )

            st.bar_chart(df_docs.set_index("Document"))

        # ---------- Document Types ----------
        st.subheader("Document Type Distribution")

        doc_types = [f.split(".")[-1] for f in os.listdir(UPLOAD_DIR)]

        if doc_types:
            df_types = pd.DataFrame(
                Counter(doc_types).items(),
                columns=["Type", "Count"]
            )

            fig, ax = plt.subplots()
            ax.pie(df_types["Count"], labels=df_types["Type"], autopct="%1.1f%%")
            ax.axis("equal")

            st.pyplot(fig)

        # ---------- Answer Quality ----------
        st.subheader("Answer Quality Metrics")

        cited = [c for c in chats if any("Ref:" in r for r in c.get("refs", []))]
        citation_rate = len(cited) / len(chats) if chats else 0

        st.metric("Citation Rate", f"{citation_rate*100:.2f}%")

        # ---------- Feedback ----------
        st.subheader("Feedback Analytics")

        if feedback:
            avg_rating = sum(f["rating"] for f in feedback) / len(feedback)
            low = len([f for f in feedback if f["rating"] <= 2])

            st.metric("Average Rating", f"{avg_rating:.2f} ⭐")
            st.metric("Low Rated Answers (≤2)", low)

        else:
            st.info("No feedback yet")

    # =================================================
    # ================= CHAT HISTORY ==================
    # =================================================
    elif page == "Chat History":

        st.header("📜 Full Chat History with Feedback")

        chats = db.load_chat()

        if not chats:
            st.info("No chat history available.")

        else:

            for i, msg in enumerate(reversed(chats), 1):

                st.markdown(f"### Chat #{i}")

                st.write(f"**Q:** {msg['question']}")
                st.write(f"**A:** {msg['answer']}")
                st.write(f"**Confidence:** {msg.get('confidence', 0)}%")

                if msg.get("refs"):
                    st.write("**References:**")
                    for r in msg["refs"]:
                        st.write(f"- {r}")
                else:
                    st.write("**References:** None")

                if msg.get("rating"):
                    st.write(f"**Rating:** ⭐ {msg['rating']}")
                    if msg.get("comment"):
                        st.write(f"💬 Comment: {msg['comment']}")
                else:
                    st.write("**Feedback:** Not provided")

                st.markdown("---")

        if st.button("⬇ Export Full Chat to PDF"):

            pdf_bytes = utils.export_chat_to_pdf_bytes(chats)

            st.download_button(
                "Download chat as PDF",
                data=pdf_bytes,
                file_name="full_chat_history.pdf",
                mime="application/pdf"
            )
            # ================= SIDEBAR LOGOUT =================
st.sidebar.markdown(f"👤 {st.session_state.get('username', 'User')}")

if st.sidebar.button("🚪 Logout"):
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.page = "home"
    st.session_state.chat = []
    st.session_state.docs = []
    st.rerun()