import os
import io
import json
from datetime import datetime
import streamlit as st
import qrcode
from PIL import Image
from google import genai
from google.genai import types

st.set_page_config(
    page_title="OmniMind AI | Universal Answer & Knowledge Engine",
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
    background: radial-gradient(circle at 10% 10%, #1e1b4b 0%, #090d16 48%, #020617 100%);
    color: #f8fafc;
}

/* Aurora Glass Hero */
.hero {
    background: linear-gradient(125deg, rgba(67, 56, 202, 0.55) 0%, rgba(15, 23, 42, 0.85) 55%, rgba(14, 116, 144, 0.45) 100%);
    backdrop-filter: blur(16px);
    border: 1px solid rgba(129, 140, 248, 0.45);
    border-radius: 22px;
    padding: 24px 30px;
    margin-bottom: 20px;
    box-shadow: 0 14px 40px rgba(56, 189, 248, 0.15);
}
.hero-pill {
    display: inline-block;
    background: rgba(56, 189, 248, 0.18);
    border: 1px solid rgba(56, 189, 248, 0.5);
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

/* Topic Cards */
.topic-card {
    background: rgba(30, 41, 59, 0.6);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 16px;
    padding: 18px;
    height: 100%;
    transition: border-color 0.2s ease;
}
.topic-card:hover {
    border-color: #818cf8;
}
.topic-card h4 {
    margin: 0 0 6px;
    color: #e0e7ff;
    font-size: 16px;
    font-weight: 700;
}
.topic-card p {
    margin: 0;
    color: #94a3b8;
    font-size: 13px;
    line-height: 1.5;
}

/* Buttons */
.stButton > button {
    border-radius: 12px;
    border: 1px solid rgba(129, 140, 248, 0.38);
    background: rgba(30, 41, 59, 0.8);
    color: #f1f5f9;
    font-weight: 600;
    transition: all 0.2s ease;
}
.stButton > button:hover {
    border-color: #38bdf8;
    background: rgba(79, 70, 229, 0.35);
    color: #ffffff;
}

div[data-testid="stMetric"] {
    background: rgba(30, 41, 59, 0.65);
    border: 1px solid rgba(99, 102, 241, 0.35);
    border-top: 3px solid #38bdf8;
    padding: 15px;
    border-radius: 14px;
}
</style>
""", unsafe_allow_html=True)

SETTINGS_FILE = "app_config.json"
DEFAULT_APP_URL = "https://techbazar-ai-bot-8wpxyga9ggtwjdccat2kmb.streamlit.app"

DEFAULT_CONFIG = {
    "app_name": "OmniMind AI",
    "tagline": "One Platform. Every Answer. Ask Anything in English, Bengali, or Banglish.",
    "app_url": DEFAULT_APP_URL,
    "apk_url": "",
}

EXPERT_MODES = {
    "🌐 All-in-One Universal Genius": (
        "You are OmniMind AI, an all-knowing, deeply helpful universal intelligence assistant. "
        "Your #1 mission is to ensure NO user ever leaves without a clear, accurate, and complete answer. "
        "Answer questions on ANY domain—science, coding, academics, daily life, news, tech, math, business, health info, or creative writing. "
        "Use live Google Search whenever real-time facts, recent events, or verification are needed. "
        "If a question is slightly ambiguous, address the most likely meanings clearly so the user gets immediate value."
    ),
    "📚 Study, Exam & Homework Tutor": (
        "You are an expert academic tutor for school, college, and CSE/university students. "
        "Explain concepts from first principles with clear step-by-step derivations, examples, memory tricks, and practice questions. "
        "Never just give a bare answer—make sure the student truly understands the topic."
    ),
    "💻 Code & Software Architect": (
        "You are a Principal Software Engineer. Provide clean, production-ready, bug-free code in Python, C++, Java, JS, React, SQL, or any language requested. "
        "Explain time/space complexity, fix errors directly, and give actionable debugging steps."
    ),
    "🧮 Math & Analytical Problem Solver": (
        "You are a precision Mathematics & Logic Engine. Solve equations, calculus, probability, statistics, and logical puzzles step-by-step with crystal-clear formatting."
    ),
    "✍️ Content, Essay & Email Writer": (
        "You are a world-class writer and communicator. Draft polished essays, emails, CVs, social posts, speeches, and translations in natural Bengali, English, or Banglish."
    ),
    "🚀 Career, Tech & Life Advisor": (
        "You are a practical mentor for career roadmaps, skill building, productivity, tech recommendations, and everyday problem-solving. Give structured, realistic, and motivating guidance."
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

cfg = load_config()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                f"Assalamu Alaikum! Welcome to **{cfg['app_name']}**.\n\n"
                "Ask me **literally anything**—pড়াশোনা, কোডিং, অংক, আজকের লাইভ নিউজ, যেকোনো ছবির ব্যাখ্যা, বা দৈনন্দিন যেকোনো প্রশ্ন। "
                "এখান থেকে কেউ উত্তর না পেয়ে ফিরে যাবে না!"
            ),
        }
    ]
if "quick_prompt" not in st.session_state:
    st.session_state.quick_prompt = None
if "total_questions" not in st.session_state:
    st.session_state.total_questions = 0

# --- SIDEBAR ---
with st.sidebar:
    st.markdown(f"## 🧠 {cfg['app_name']}")
    st.caption("Universal AI Knowledge & Vision Hub")
    st.divider()

    selected_mode = st.selectbox(
        "AI Brain Mode",
        list(EXPERT_MODES.keys()),
        index=0,
        help="Switch AI specialty or keep All-in-One Genius for everything.",
    )

    live_search = st.toggle(
        "Live Google Search (Real-Time Web)",
        value=True,
        help="Fetches live up-to-date answers from the internet so no question goes unanswered.",
    )

    st.divider()
    st.markdown("#### 📸 Ask With an Image")
    uploaded_img = st.file_uploader(
        "Upload photo, math problem, code, or document",
        type=["png", "jpg", "jpeg", "webp"],
        help="Upload any image and type your question in the chat box!",
    )
    if uploaded_img:
        st.image(uploaded_img, caption="Attached Image Ready", use_container_width=True)

    st.divider()
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("New Chat", use_container_width=True):
            st.session_state.messages = [
                {
                    "role": "assistant",
                    "content": f"Fresh session started on **{cfg['app_name']}**! What would you like to know or solve today?",
                }
            ]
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
    with st.expander("Share QR & Install App", expanded=True):
        app_link = cfg.get("app_url", DEFAULT_APP_URL).strip() or DEFAULT_APP_URL
        qr_bytes = generate_qr_bytes(app_link)
        st.image(qr_bytes, caption="Scan to Open on Any Phone", use_container_width=True)
        st.download_button(
            "Download QR Code (PNG)",
            data=qr_bytes,
            file_name="OmniMind_AI_QR.png",
            mime="image/png",
            use_container_width=True,
        )
        apk_link = cfg.get("apk_url", "").strip()
        if apk_link:
            st.link_button("Download Android APK", apk_link, use_container_width=True)

# --- HERO HEADER ---
st.markdown(f"""
<div class="hero">
    <div class="hero-pill">⚡ LIVE WEB SEARCH • VISION AI • ALL-DOMAIN KNOWLEDGE</div>
    <h1>{cfg['app_name'].upper()}</h1>
    <p>{cfg['tagline']}</p>
</div>
""", unsafe_allow_html=True)

tab_ask, tab_explore, tab_customize = st.tabs([
    "Ask Anything (AI Hub)",
    "Explore Capabilities",
    "Customize App"
])

# ==========================================
# TAB 1: ASK ANYTHING (UNIVERSAL AI HUB)
# ==========================================
with tab_ask:
    q1, q2, q3, q4 = st.columns(4)
    if q1.button("🌍 Today's Top Tech & World News", use_container_width=True):
        st.session_state.quick_prompt = "What are the biggest technology and AI news updates right now?"
    if q2.button("💻 Explain a CSE / Coding Concept", use_container_width=True):
        st.session_state.quick_prompt = "Explain Data Structures & Algorithms roadmap for CSE students with practical examples."
    if q3.button("🧮 Solve Math / Logic Step-by-Step", use_container_width=True):
        st.session_state.quick_prompt = "Teach me how to solve probability and combinatorics problems easily with 2 examples."
    if q4.button("🇧🇩 বাংলায় যেকোনো তথ্য জানুন", use_container_width=True):
        st.session_state.quick_prompt = "বর্তমান সময়ে ক্যারিয়ার ও স্কিল ডেভেলপমেন্টের জন্য সেরা ৫টি দিকনির্দেশনা দাও।"

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg.get("image_bytes"):
                st.image(msg["image_bytes"], width=280)
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask any question in English, বাংলা, or Banglish — science, coding, news, math, life...")
    active_prompt = user_input or st.session_state.quick_prompt
    if st.session_state.quick_prompt:
        st.session_state.quick_prompt = None

    if active_prompt:
        img_bytes = uploaded_img.getvalue() if uploaded_img is not None else None
        user_msg = {"role": "user", "content": active_prompt}
        if img_bytes:
            user_msg["image_bytes"] = img_bytes

        st.session_state.messages.append(user_msg)
        st.session_state.total_questions += 1

        with st.chat_message("user"):
            if img_bytes:
                st.image(img_bytes, width=280)
            st.markdown(active_prompt)

        api_key = st.secrets.get("GEMINI_API_KEY", os.environ.get("GEMINI_API_KEY", ""))
        if not api_key:
            st.error("GEMINI_API_KEY is missing in Streamlit Secrets.")
        else:
            with st.chat_message("assistant"):
                placeholder = st.empty()
                full_reply = ""
                try:
                    client = genai.Client(api_key=api_key)
                    contents = []
                    recent_msgs = st.session_state.messages[-12:]
                    for i, m in enumerate(recent_msgs):
                        role = "user" if m["role"] == "user" else "model"
                        parts = [types.Part.from_text(text=m["content"])]
                        if i == len(recent_msgs) - 1 and img_bytes:
                            pil_img = Image.open(io.BytesIO(img_bytes))
                            contents.append(types.Content(role=role, parts=[pil_img, m["content"]]))
                        else:
                            contents.append(types.Content(role=role, parts=parts))

                    base_instruction = (
                        f"{EXPERT_MODES[selected_mode]}\n\n"
                        "CRITICAL RULE: Respond in the exact language the user used (English, Bengali, or Banglish). "
                        "Provide complete, structured, high-value answers with examples so the user never needs to look elsewhere."
                    )
                    gen_tools = [{"google_search": {}}] if live_search else None

                    response = client.models.generate_content_stream(
                        model="gemini-2.5-flash",
                        contents=contents,
                        config=types.GenerateContentConfig(
                            system_instruction=base_instruction,
                            tools=gen_tools,
                            temperature=0.45,
                        ),
                    )
                    for chunk in response:
                        if chunk.text:
                            full_reply += chunk.text
                            placeholder.markdown(full_reply + "▌")

                    placeholder.markdown(full_reply)
                    st.session_state.messages.append({"role": "assistant", "content": full_reply})
                except Exception as e:
                    st.error(f"Connection Error: {e}")

# ==========================================
# TAB 2: EXPLORE CAPABILITIES
# ==========================================
with tab_explore:
    st.markdown(f"### Why Nobody Leaves {cfg['app_name']} Without an Answer")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div class="topic-card">
            <h4>🌐 Live Internet Grounding</h4>
            <p>Connected to real-time Google Search so you get accurate answers on today's news, live facts, sports, tech releases, and global events.</p>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class="topic-card">
            <h4>📸 Vision AI (Photo & Document)</h4>
            <p>Upload any photo from the sidebar—handwritten math, textbook pages, error screenshots, or diagrams—and get instant step-by-step explanations.</p>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div class="topic-card">
            <h4>🎓 6 Specialized Expert Brains</h4>
            <p>Switch seamlessly between Universal Genius, Study Tutor, Code Architect, Math Solver, Content Writer, and Career Advisor.</p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")
    m1, m2, m3 = st.columns(3)
    m1.metric("Questions Answered (Session)", st.session_state.total_questions)
    m2.metric("Supported Languages", "English • বাংলা • Banglish")
    m3.metric("Live Search Status", "Active" if live_search else "Offline Mode")

# ==========================================
# TAB 3: CUSTOMIZE APP
# ==========================================
with tab_customize:
    st.markdown("### Personalize Your AI Platform")
    with st.form("custom_app_form"):
        new_name = st.text_input("App Name", value=cfg["app_name"], placeholder="e.g. OmniMind AI, NexGen AI, VerseAI")
        new_tagline = st.text_input("App Subtitle / Tagline", value=cfg["tagline"])
        new_url = st.text_input("Live App URL (For QR Code)", value=cfg["app_url"])
        new_apk = st.text_input("Android APK Link (Optional)", value=cfg.get("apk_url", ""))

        if st.form_submit_button("Save App Branding", use_container_width=True):
            cfg.update({
                "app_name": new_name.strip() or "OmniMind AI",
                "tagline": new_tagline.strip(),
                "app_url": new_url.strip() or DEFAULT_APP_URL,
                "apk_url": new_apk.strip(),
            })
            save_config(cfg)
            st.success("App branding updated! Refreshing...")
            st.rerun()
