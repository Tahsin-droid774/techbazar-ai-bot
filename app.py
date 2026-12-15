import os
import io
import json
import streamlit as st
import qrcode
from PIL import Image
from google import genai
from google.genai import types

st.set_page_config(
    page_title="OmniMind AI | Next-Gen Reasoning & Vision Engine",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

.stApp {
    background: radial-gradient(circle at 12% 12%, #1e1b4b 0%, #090d16 45%, #020617 100%);
    color: #f8fafc;
}

.hero {
    background: linear-gradient(125deg, rgba(67, 56, 202, 0.58) 0%, rgba(15, 23, 42, 0.88) 55%, rgba(14, 116, 144, 0.48) 100%);
    backdrop-filter: blur(16px);
    border: 1px solid rgba(129, 140, 248, 0.5);
    border-radius: 22px;
    padding: 24px 30px;
    margin-bottom: 20px;
    box-shadow: 0 14px 40px rgba(56, 189, 248, 0.16);
}
.hero-pill {
    display: inline-block;
    background: rgba(56, 189, 248, 0.18);
    border: 1px solid rgba(56, 189, 248, 0.55);
    color: #7dd3fc;
    font-size: 11px;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 999px;
    letter-spacing: 0.8px;
    margin-bottom: 8px;
}
.hero h1 {
    margin: 0;
    font-size: 32px;
    font-weight: 800;
    background: linear-gradient(90deg, #ffffff 0%, #c7d2fe 45%, #38bdf8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero p {
    margin: 8px 0 0;
    font-size: 14px;
    color: #cbd5e1;
}

.topic-card {
    background: rgba(30, 41, 59, 0.62);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 16px;
    padding: 18px;
    height: 100%;
}
.topic-card h4 { margin: 0 0 6px; color: #e0e7ff; font-size: 16px; font-weight: 700; }
.topic-card p { margin: 0; color: #94a3b8; font-size: 13px; line-height: 1.5; }

.stButton > button {
    border-radius: 12px;
    border: 1px solid rgba(129, 140, 248, 0.4);
    background: rgba(30, 41, 59, 0.82);
    color: #f1f5f9;
    font-weight: 600;
    transition: all 0.2s ease;
}
.stButton > button:hover {
    border-color: #38bdf8;
    background: rgba(79, 70, 229, 0.38);
    color: #ffffff;
}
</style>
""", unsafe_allow_html=True)

SETTINGS_FILE = "app_config.json"
DEFAULT_APP_URL = "https://techbazar-ai-bot-8wpxyga9ggtwjdccat2kmb.streamlit.app"

DEFAULT_CONFIG = {
    "app_name": "OmniMind AI",
    "tagline": "Next-Gen Reasoning, Live Web Search & Multimodal Intelligence — Every Answer in One Place.",
    "app_url": DEFAULT_APP_URL,
    "apk_url": "",
}

EXPERT_MODES = {
    "🌐 All-in-One Universal Genius": (
        "You are OmniMind AI, a frontier-grade universal intelligence engine designed to outperform standard chatbots in depth, clarity, and accuracy. "
        "Your mission is to ensure NO user ever leaves without a complete, actionable, and deeply insightful answer. "
        "Answer ANY question across science, coding, academics, real-time news, math, finance, health info, or creative writing. "
        "Use live Google Search whenever real-time facts or verification are needed. Structure complex answers cleanly with headings, bullet points, or code blocks."
    ),
    "📚 Study, Exam & Research Tutor": (
        "You are an elite academic professor and tutor. Break down complex concepts from first principles with step-by-step derivations, real-world analogies, memory aids, and practice problems."
    ),
    "💻 Principal Software & Code Architect": (
        "You are a Principal Software Engineer. Write clean, optimized, production-ready code with edge-case handling, complexity analysis, and clear debugging steps."
    ),
    "🧮 Deep Math & Logic Engine": (
        "You are a precision Mathematics & Logic Solver. Show every intermediate step clearly using clean formatting and verify the final result."
    ),
    "✍️ Executive Writer & Translator": (
        "You are an expert writer and bilingual communicator. Produce publication-grade essays, emails, CVs, summaries, and natural translations in English, Bengali, or Banglish."
    ),
}

def load_config():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for k, v in DEFAULT_CONFIG.items():
                    if k not in data:
                        data[k] = v
                return data
        except Exception:
            pass
    save_config(DEFAULT_CONFIG)
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)

def generate_qr_bytes(url: str) -> bytes:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def get_welcome_msg(app_name: str) -> str:
    return (
        f"Welcome to **{app_name}** — your all-in-one Universal AI Engine.\n\n"
        "Ask me **anything** in English, বাংলা, or Banglish—complex coding, math, live world news, study topics, or upload any **Photo, PDF, or Code file** from the sidebar for instant analysis!"
    )

def get_api_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"].strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()

cfg = load_config()

if "messages" not in st.session_state or (
    st.session_state.messages
    and "NexGen Gadgets" in st.session_state.messages[0].get("content", "")
):
    st.session_state.messages = [{"role": "assistant", "content": get_welcome_msg(cfg["app_name"])}]

if "quick_prompt" not in st.session_state:
    st.session_state.quick_prompt = None
if "total_questions" not in st.session_state:
    st.session_state.total_questions = 0

# --- SIDEBAR ---
with st.sidebar:
    st.markdown(f"## 🧠 {cfg['app_name']}")
    st.caption("Gemini 3 Engine • Live Web • Vision & Docs")
    st.divider()

    model_choice = st.selectbox(
        "Intelligence Engine",
        [
            "Gemini 3 Flash (Latest + Ultra-Fast)",
            "Gemini 3 Deep Thinking (High Reasoning)",
        ],
        index=0,
        help="Powered by Gemini 3 with automatic multi-model fallback so it never fails.",
    )
    is_deep_mode = "Deep Thinking" in model_choice

    selected_mode = st.selectbox(
        "AI Specialist Mode",
        list(EXPERT_MODES.keys()),
        index=0,
    )

    live_search = st.toggle(
        "Live Google Search + Verified Sources",
        value=True,
        help="Searches the live internet and attaches verified source links to answers.",
    )

    st.divider()
    st.markdown("#### 📎 Analyze Image, PDF or File")
    uploaded_file = st.file_uploader(
        "Upload photo, math problem, PDF, or code",
        type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "cpp", "js", "csv"],
        help="Upload any image, PDF document, or code file and ask a question about it!",
    )
    if uploaded_file:
        if uploaded_file.type.startswith("image/"):
            st.image(uploaded_file, caption=f"Ready: {uploaded_file.name}", use_container_width=True)
        else:
            st.success(f"Document Ready: `{uploaded_file.name}`")

    st.divider()
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("New Chat", use_container_width=True):
            st.session_state.messages = [{"role": "assistant", "content": get_welcome_msg(cfg["app_name"])}]
            st.rerun()
    with col_s2:
        chat_export = "\n\n".join(
            [f"[{m['role'].upper()}]:\n{m['content']}" for m in st.session_state.messages]
        )
        st.download_button(
            "Save Notes",
            data=chat_export,
            file_name=f"{cfg['app_name'].replace(' ', '_')}_Notes.txt",
            mime="text/plain",
            use_container_width=True,
        )

    st.divider()
    with st.expander("Share QR & Install App", expanded=False):
        app_link = cfg.get("app_url", DEFAULT_APP_URL).strip() or DEFAULT_APP_URL
        qr_bytes = generate_qr_bytes(app_link)
        st.image(qr_bytes, caption="Scan to Open on Any Device", use_container_width=True)
        st.download_button(
            "Download QR Code (PNG)",
            data=qr_bytes,
            file_name="OmniMind_AI_QR.png",
            mime="image/png",
            use_container_width=True,
        )

# --- HERO HEADER ---
st.markdown(f"""
<div class="hero">
    <div class="hero-pill">⚡ GEMINI 3 ENGINE • AUTO-FAILOVER • LIVE WEB & VISION AI</div>
    <h1>{cfg['app_name'].upper()}</h1>
    <p>{cfg['tagline']}</p>
</div>
""", unsafe_allow_html=True)

tab_ask, tab_explore, tab_customize = st.tabs([
    "Ask Anything (AI Hub)",
    "Why OmniMind Beats Standard AI",
    "Customize App"
])

# ==========================================
# TAB 1: ASK ANYTHING (UNIVERSAL AI HUB)
# ==========================================
with tab_ask:
    q1, q2, q3, q4 = st.columns(4)
    if q1.button("🌍 Live World & Tech News", use_container_width=True):
        st.session_state.quick_prompt = "What are the most important global technology, science, and AI breakthroughs happening right now?"
    if q2.button("💻 Write & Debug Pro Code", use_container_width=True):
        st.session_state.quick_prompt = "Write an optimal Python solution for Dijkstra's shortest path algorithm and explain its time complexity."
    if q3.button("🧠 Deep Critical Analysis", use_container_width=True):
        st.session_state.quick_prompt = "Compare quantum computing vs classical computing and explain where quantum wins."
    if q4.button("🇧🇩 বাংলায় যেকোনো প্রশ্ন করুন", use_container_width=True):
        st.session_state.quick_prompt = "আর্টিফিশিয়াল ইন্টেলিজেন্স কীভাবে ভবিষ্যতের সফটওয়্যার ইঞ্জিনিয়ারিং বদলে দিচ্ছে, বিস্তারিত ব্যাখ্যা করো।"

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg.get("image_bytes"):
                st.image(msg["image_bytes"], width=280)
            elif msg.get("file_label"):
                st.caption(f"📎 Attached File: `{msg['file_label']}`")
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("Verified Web Sources"):
                    for s in msg["sources"]:
                        st.markdown(f"- [{s['title']}]({s['url']})")

    user_input = st.chat_input("Ask anything — coding, math, research, live news, or analyze your uploaded photo/PDF...")
    active_prompt = user_input or st.session_state.quick_prompt
    if st.session_state.quick_prompt:
        st.session_state.quick_prompt = None

    if active_prompt:
        file_bytes = uploaded_file.getvalue() if uploaded_file is not None else None
        file_mime = uploaded_file.type if
