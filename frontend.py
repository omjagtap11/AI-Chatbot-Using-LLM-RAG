import streamlit as st
import tempfile
import os
import re
from app.rag_chat import ask_question, clear_memory
from app.pdf_loader import load_pdf
from app.chunker import chunk_text
from app.ingest_service import ingest_chunks


def md_to_html(text: str) -> str:
    """Convert markdown-style formatting to safe HTML for injection into custom divs."""
    # Escape raw HTML special chars first
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # Bold: **text**
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    # Italic: *text* or _text_
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    text = re.sub(r'_(.+?)_', r'<em>\1</em>', text)
    # Inline code: `code`
    text = re.sub(
        r'`(.+?)`',
        r'<code style="background:rgba(0,210,180,0.1);padding:1px 5px;'
        r'border-radius:4px;font-family:\'JetBrains Mono\',monospace;font-size:0.85em;">\1</code>',
        text
    )
    # Process line by line to handle bullet lists & paragraphs
    lines = text.split('\n')
    result = []
    in_list = False
    for line in lines:
        stripped = line.strip()
        if re.match(r'^[\*\-\u2022]\s+', stripped):
            if not in_list:
                result.append('<ul style="margin:0.5rem 0 0.5rem 0;padding:0;list-style:none;">')
                in_list = True
            item = re.sub(r'^[\*\-\u2022]\s+', '', stripped)
            result.append(
                f'<li style="display:flex;align-items:flex-start;gap:8px;'
                f'margin:0.45rem 0;color:#cbd5e1;line-height:1.6;">'
                f'<span style="color:#00d2b4;font-size:0.65em;margin-top:0.45em;flex-shrink:0;">◆</span>'
                f'<span>{item}</span></li>'
            )
        else:
            if in_list:
                result.append('</ul>')
                in_list = False
            if stripped == '':
                result.append('<div style="height:0.4rem"></div>')
            else:
                result.append(f'<p style="margin:0 0 0.3rem 0;line-height:1.7;">{line}</p>')
    if in_list:
        result.append('</ul>')
    return '\n'.join(result)


st.set_page_config(
    page_title="DocMind AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── GLOBAL STYLES ────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@400;500&family=Inter:wght@300;400;500&display=swap');

/* ── Reset & base ── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html, body, [data-testid="stAppViewContainer"] {
    background: #080c14 !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
}

/* Animated background mesh */
[data-testid="stAppViewContainer"]::before {
    content: '';
    position: fixed;
    inset: 0;
    background:
        radial-gradient(ellipse 80% 60% at 10% 10%, rgba(0,210,180,0.07) 0%, transparent 60%),
        radial-gradient(ellipse 60% 80% at 90% 80%, rgba(99,102,241,0.06) 0%, transparent 60%),
        radial-gradient(ellipse 50% 50% at 50% 50%, rgba(0,0,0,0) 0%, #080c14 100%);
    pointer-events: none;
    z-index: 0;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: rgba(10,16,28,0.95) !important;
    border-right: 1px solid rgba(0,210,180,0.12) !important;
    backdrop-filter: blur(20px);
}

[data-testid="stSidebar"] > div:first-child {
    padding: 0 !important;
}

/* Hide default streamlit chrome */
#MainMenu, footer, header { visibility: hidden !important; }
[data-testid="stToolbar"] { display: none !important; }

/* ── Typography ── */
h1, h2, h3 { font-family: 'Syne', sans-serif !important; }

/* ── Chat messages ── */
[data-testid="stChatMessage"] {
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(0,210,180,0.3); border-radius: 4px; }

/* ── Input box — professional command bar ── */
[data-testid="stChatInput"] {
    background: rgba(8,12,20,0.85) !important;
    border-top: 1px solid rgba(0,210,180,0.1) !important;
    padding: 1rem 1.5rem 1.2rem !important;
    backdrop-filter: blur(20px) !important;
}

[data-testid="stChatInput"] > div {
    background: rgba(255,255,255,0.035) !important;
    border: 1px solid rgba(0,210,180,0.22) !important;
    border-radius: 14px !important;
    box-shadow:
        0 0 0 0 rgba(0,210,180,0),
        0 4px 24px rgba(0,0,0,0.35),
        inset 0 1px 0 rgba(255,255,255,0.04) !important;
    transition: border-color 0.25s, box-shadow 0.25s !important;
    padding: 0 !important;
}

[data-testid="stChatInput"] > div:focus-within {
    border-color: rgba(0,210,180,0.55) !important;
    box-shadow:
        0 0 0 3px rgba(0,210,180,0.07),
        0 4px 32px rgba(0,0,0,0.4),
        inset 0 1px 0 rgba(255,255,255,0.05) !important;
}

[data-testid="stChatInput"] textarea {
    background: transparent !important;
    border: none !important;
    border-radius: 14px !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.93rem !important;
    font-weight: 400 !important;
    line-height: 1.6 !important;
    letter-spacing: 0.01em !important;
    caret-color: #00d2b4 !important;
    padding: 0.85rem 1rem !important;
    min-height: 52px !important;
    resize: none !important;
    box-shadow: none !important;
    outline: none !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #334155 !important;
    font-style: italic !important;
    font-size: 0.88rem !important;
}

/* Send button */
[data-testid="stChatInput"] button {
    background: linear-gradient(135deg, #00d2b4, #6366f1) !important;
    border: none !important;
    border-radius: 10px !important;
    margin: 6px !important;
    width: 38px !important;
    height: 38px !important;
    min-width: 38px !important;
    padding: 0 !important;
    box-shadow: 0 0 14px rgba(0,210,180,0.3) !important;
    transition: transform 0.15s, box-shadow 0.15s !important;
}

[data-testid="stChatInput"] button:hover {
    transform: scale(1.07) !important;
    box-shadow: 0 0 22px rgba(0,210,180,0.5) !important;
}

[data-testid="stChatInput"] button svg {
    color: #fff !important;
    fill: #fff !important;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, rgba(0,210,180,0.15), rgba(99,102,241,0.1)) !important;
    border: 1px solid rgba(0,210,180,0.3) !important;
    border-radius: 10px !important;
    color: #00d2b4 !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    letter-spacing: 0.04em !important;
    padding: 0.5rem 1rem !important;
    transition: all 0.2s ease !important;
    width: 100% !important;
}
.stButton > button:hover {
    background: linear-gradient(135deg, rgba(0,210,180,0.28), rgba(99,102,241,0.2)) !important;
    border-color: rgba(0,210,180,0.6) !important;
    box-shadow: 0 0 20px rgba(0,210,180,0.15) !important;
    transform: translateY(-1px) !important;
}
.stButton > button:active { transform: translateY(0) !important; }

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    background: rgba(255,255,255,0.025) !important;
    border: 1px dashed rgba(0,210,180,0.25) !important;
    border-radius: 12px !important;
    padding: 0.75rem !important;
    transition: border-color 0.2s;
}
[data-testid="stFileUploader"]:hover {
    border-color: rgba(0,210,180,0.5) !important;
}
[data-testid="stFileUploader"] label {
    color: #94a3b8 !important;
    font-size: 0.82rem !important;
}

/* ── Alerts ── */
[data-testid="stSuccess"] {
    background: rgba(0,210,180,0.08) !important;
    border: 1px solid rgba(0,210,180,0.25) !important;
    border-radius: 10px !important;
    color: #00d2b4 !important;
}
[data-testid="stInfo"] {
    background: rgba(99,102,241,0.08) !important;
    border: 1px solid rgba(99,102,241,0.25) !important;
    border-radius: 10px !important;
    color: #a5b4fc !important;
}
[data-testid="stError"] {
    background: rgba(239,68,68,0.08) !important;
    border: 1px solid rgba(239,68,68,0.25) !important;
    border-radius: 10px !important;
}

/* ── Spinner ── */
[data-testid="stSpinner"] { color: #00d2b4 !important; }

/* ── Dividers ── */
hr {
    border: none !important;
    border-top: 1px solid rgba(255,255,255,0.06) !important;
    margin: 1rem 0 !important;
}
</style>
""", unsafe_allow_html=True)


# ─── SESSION STATE ─────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chat_titles" not in st.session_state:
    st.session_state.chat_titles = []


# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:

    # Logo / brand
    st.markdown("""
    <div style="padding: 1.6rem 1.4rem 1rem;">
        <div style="display:flex; align-items:center; gap:10px; margin-bottom:4px;">
            <div style="
                width:36px; height:36px; border-radius:10px;
                background: linear-gradient(135deg,#00d2b4,#6366f1);
                display:flex; align-items:center; justify-content:center;
                font-size:18px; flex-shrink:0;
                box-shadow: 0 0 16px rgba(0,210,180,0.35);
            ">🧠</div>
            <div>
                <div style="font-family:'Syne',sans-serif; font-weight:800;
                            font-size:1.15rem; color:#f1f5f9; letter-spacing:-0.01em;">
                    DocMind
                </div>
                <div style="font-size:0.7rem; color:#00d2b4; letter-spacing:0.12em;
                            font-family:'JetBrains Mono',monospace; margin-top:-1px;">
                    AI · RAG · GEMINI
                </div>
            </div>
        </div>
    </div>
    <div style="height:1px; background:linear-gradient(90deg,rgba(0,210,180,0.4),transparent);
                margin:0 1.4rem 1.2rem;"></div>
    """, unsafe_allow_html=True)

    # ── Upload section ──
    st.markdown("""
    <div style="padding: 0 1.2rem 0.5rem;">
        <div style="font-family:'Syne',sans-serif; font-size:0.78rem; font-weight:700;
                    letter-spacing:0.1em; color:#64748b; text-transform:uppercase;">
            📄 &nbsp;Document
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.container():
        uploaded_file = st.file_uploader(
            "Drop your PDF here",
            type=["pdf"],
            label_visibility="collapsed"
        )

    if uploaded_file is not None:
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:8px; margin:0.5rem 1.2rem;
                    background:rgba(0,210,180,0.06); border-radius:8px; padding:8px 12px;
                    border:1px solid rgba(0,210,180,0.15);">
            <span style="font-size:14px;">📎</span>
            <span style="font-size:0.78rem; color:#94a3b8; font-family:'JetBrains Mono',monospace;
                         overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">
                {uploaded_file.name}
            </span>
        </div>
        """, unsafe_allow_html=True)

        if st.button("⬆ &nbsp;Upload & Index PDF"):
            try:
                with st.spinner("Indexing document…"):
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                        tmp.write(uploaded_file.getbuffer())
                        pdf_path = tmp.name
                    text   = load_pdf(pdf_path)
                    chunks = chunk_text(text)
                    ingest_chunks(chunks, uploaded_file.name)
                    os.remove(pdf_path)
                st.success(f"✓ Indexed {len(chunks)} chunks")
            except Exception as e:
                st.error(f"Failed: {str(e)}")

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # ── Clear history ──
    st.markdown("""
    <div style="padding: 0 1.2rem 0.5rem;">
        <div style="font-family:'Syne',sans-serif; font-size:0.78rem; font-weight:700;
                    letter-spacing:0.1em; color:#64748b; text-transform:uppercase;">
            🗑 &nbsp;Session
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("Clear Chat History"):
        st.session_state.messages = []
        st.session_state.chat_titles = []
        clear_memory()
        st.rerun()

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # ── Chat history ──
    st.markdown("""
    <div style="padding: 0 1.2rem 0.5rem;">
        <div style="font-family:'Syne',sans-serif; font-size:0.78rem; font-weight:700;
                    letter-spacing:0.1em; color:#64748b; text-transform:uppercase;">
            💬 &nbsp;History
        </div>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.chat_titles:
        st.markdown("""
        <div style="margin:0 1.2rem; padding:10px 12px; border-radius:8px;
                    background:rgba(255,255,255,0.02); border:1px solid rgba(255,255,255,0.05);">
            <span style="font-size:0.78rem; color:#475569; font-style:italic;">
                No conversations yet
            </span>
        </div>
        """, unsafe_allow_html=True)
    else:
        history_html = ""
        for i, title in enumerate(reversed(st.session_state.chat_titles[-12:])):
            opacity = max(0.4, 1 - i * 0.07)
            history_html += f"""
            <div style="display:flex; align-items:flex-start; gap:8px; margin:0 1.2rem 4px;
                        padding:8px 10px; border-radius:8px; opacity:{opacity};
                        background:rgba(255,255,255,0.02); border:1px solid rgba(255,255,255,0.04);
                        transition: all 0.15s;">
                <span style="font-size:10px; color:#00d2b4; margin-top:3px; flex-shrink:0;">◆</span>
                <span style="font-size:0.77rem; color:#94a3b8; line-height:1.4;
                             overflow:hidden; display:-webkit-box;
                             -webkit-line-clamp:2; -webkit-box-orient:vertical;">
                    {title}
                </span>
            </div>
            """
        st.markdown(history_html, unsafe_allow_html=True)


# ─── MAIN AREA ─────────────────────────────────────────────────────────────────

# Header
st.markdown("""
<div style="padding: 2.2rem 0 1rem; max-width:860px; margin:0 auto;">
    <div style="display:flex; align-items:center; gap:14px; margin-bottom:0.4rem;">
        <div style="
            width:44px; height:44px; border-radius:12px; flex-shrink:0;
            background:linear-gradient(135deg,#00d2b4,#6366f1);
            display:flex; align-items:center; justify-content:center;
            font-size:22px;
            box-shadow: 0 0 24px rgba(0,210,180,0.4), 0 4px 20px rgba(0,0,0,0.4);
        ">🧠</div>
        <div>
            <h1 style="font-family:'Syne',sans-serif; font-size:1.7rem; font-weight:800;
                       color:#f1f5f9; letter-spacing:-0.02em; line-height:1;">
                DocMind <span style="
                    background:linear-gradient(90deg,#00d2b4,#6366f1);
                    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
                ">AI</span>
            </h1>
            <p style="font-size:0.82rem; color:#475569; margin-top:3px;
                      font-family:'JetBrains Mono',monospace; letter-spacing:0.04em;">
                Powered by Gemini + Pinecone + RAG
            </p>
        </div>
    </div>
    <div style="height:1px; background:linear-gradient(90deg,rgba(0,210,180,0.3),rgba(99,102,241,0.2),transparent);
                margin-top:1.2rem;"></div>
</div>
""", unsafe_allow_html=True)

# ── Empty state ──
if not st.session_state.messages:
    st.markdown("""
    <div style="max-width:860px; margin:3rem auto; text-align:center;">
        <div style="
            display:inline-flex; flex-direction:column; align-items:center; gap:1rem;
            padding:3rem 2.5rem;
            background:rgba(255,255,255,0.02);
            border:1px solid rgba(255,255,255,0.06);
            border-radius:20px;
            backdrop-filter:blur(10px);
        ">
            <div style="font-size:3rem;">🔍</div>
            <div>
                <div style="font-family:'Syne',sans-serif; font-size:1.1rem; font-weight:700;
                            color:#cbd5e1; margin-bottom:0.4rem;">
                    Ask anything about your documents
                </div>
                <div style="font-size:0.83rem; color:#475569; line-height:1.6; max-width:380px;">
                    Upload a PDF in the sidebar, then start asking questions.
                    DocMind will retrieve relevant passages and generate accurate answers.
                </div>
            </div>
            <div style="display:flex; gap:10px; flex-wrap:wrap; justify-content:center; margin-top:0.5rem;">
                <div style="padding:6px 14px; background:rgba(0,210,180,0.08);
                            border:1px solid rgba(0,210,180,0.2); border-radius:20px;
                            font-size:0.75rem; color:#00d2b4; font-family:'JetBrains Mono',monospace;">
                    Summarise document
                </div>
                <div style="padding:6px 14px; background:rgba(99,102,241,0.08);
                            border:1px solid rgba(99,102,241,0.2); border-radius:20px;
                            font-size:0.75rem; color:#a5b4fc; font-family:'JetBrains Mono',monospace;">
                    Find key insights
                </div>
                <div style="padding:6px 14px; background:rgba(0,210,180,0.08);
                            border:1px solid rgba(0,210,180,0.2); border-radius:20px;
                            font-size:0.75rem; color:#00d2b4; font-family:'JetBrains Mono',monospace;">
                    Compare sections
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ── Chat messages ──
chat_container = st.container()

with chat_container:
    for i, message in enumerate(st.session_state.messages):
        if message["role"] == "user":
            st.markdown(f"""
            <div style="display:flex; justify-content:flex-end; margin:0.75rem 0; max-width:860px; margin-left:auto; margin-right:auto;">
                <div style="
                    max-width:75%;
                    background:linear-gradient(135deg,rgba(0,210,180,0.14),rgba(99,102,241,0.1));
                    border:1px solid rgba(0,210,180,0.2);
                    border-radius:18px 18px 4px 18px;
                    padding:0.9rem 1.1rem;
                    position:relative;
                ">
                    <div style="font-size:0.68rem; font-family:'JetBrains Mono',monospace;
                                color:#00d2b4; letter-spacing:0.08em; margin-bottom:5px;
                                text-transform:uppercase;">You</div>
                    <div style="font-size:0.92rem; color:#e2e8f0; line-height:1.6;">
                        {md_to_html(message["content"])}
                    </div>
                </div>
                <div style="
                    width:32px; height:32px; border-radius:50%; flex-shrink:0;
                    background:linear-gradient(135deg,#00d2b4,#6366f1);
                    display:flex; align-items:center; justify-content:center;
                    font-size:14px; margin-left:8px; align-self:flex-end;
                ">👤</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div style="display:flex; align-items:flex-start; gap:10px; margin:0.75rem 0;
                        max-width:860px; margin-left:auto; margin-right:auto;">
                <div style="
                    width:32px; height:32px; border-radius:50%; flex-shrink:0;
                    background:linear-gradient(135deg,#0f1929,#1a2540);
                    border:1px solid rgba(0,210,180,0.3);
                    display:flex; align-items:center; justify-content:center;
                    font-size:14px;
                    box-shadow: 0 0 10px rgba(0,210,180,0.15);
                ">🧠</div>
                <div style="
                    max-width:78%;
                    background:rgba(255,255,255,0.03);
                    border:1px solid rgba(255,255,255,0.07);
                    border-radius:4px 18px 18px 18px;
                    padding:0.9rem 1.15rem;
                ">
                    <div style="font-size:0.68rem; font-family:'JetBrains Mono',monospace;
                                color:#6366f1; letter-spacing:0.08em; margin-bottom:5px;
                                text-transform:uppercase;">DocMind AI</div>
                    <div style="font-size:0.92rem; color:#cbd5e1; line-height:1.7;">
                        {md_to_html(message["content"])}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

# ── Input ──
st.markdown("<div style='height:4rem'></div>", unsafe_allow_html=True)

question = st.chat_input("Ask a question about your documents — press Enter to send")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    title = question[:45] + "…" if len(question) > 45 else question
    st.session_state.chat_titles.append(title)

    with st.spinner("Retrieving and reasoning…"):
        result = ask_question(question)
        answer = result["answer"]

    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.rerun()