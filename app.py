import os
import io
import json
import streamlit as st
import qrcode
from PIL import Image
from google import genai
from google.genai import types

st.set_page_config(
    page_title="OmniMind AI | Universal Knowledge & Vision Engine",
    page_icon="🧠",
    layout="wide",
)

st.markdown("""
<style>
.stApp {
    background: radial-gradient(circle at 15% 15%, #1e1b4b 0%, #090d16 50%, #020617 100%);
    color: #f8fafc;
}
.hero {
    background: linear-gradient(125deg, #312e81 0%, #0f172a 60%, #164e63 100%);
    border: 1px solid #6366f1;
    border-radius: 18px;
    padding: 22px 28px;
    margin-bottom: 18px;
}
.hero h1 { margin: 0; font-size: 30px; color: #a5b4fc; }
.hero p { margin: 6px 0 0; font-size: 14px; color: #cbd5e1; }
.card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 14px;
    padding: 16px;
}
</style>
""", unsafe_allow_html=True)

SETTINGS_FILE = "app_config.json"
DEFAULT_APP_URL = "https://techbazar-ai-bot-8wpxyga9ggtwjdccat2kmb.streamlit.app"

DEFAULT_CONFIG = {
    "app_name": "OmniMind AI",
    "tagline": "One Platform. Every Answer. Ask Anything in English, Bengali, or Banglish.",
    "app_url": DEFAULT_APP_URL,
}

EXPERT_MODES = {
    "All-in-One Universal Genius": (
        "You are OmniMind AI, an all-knowing universal AI engine. "
        "Ensure NO user ever leaves without a clear, complete, and accurate answer. "
        "Answer ANY topic: science, coding, study, math, news, writing, or daily life. "
        "Use live Google Search for current facts. Reply in the user's language."
    ),
    "Study & Exam Tutor": (
        "You are an expert academic tutor. Explain topics step-by-step with "
        "clear derivations, simple analogies, and practice examples."
    ),
    "Code & Software Architect": (
        "You are a Principal Software Engineer. Write clean, bug-free code "
        "with complexity analysis and clear debugging steps."
    ),
    "Math & Logic Solver": (
        "You are a precision Math & Logic Engine. Solve problems step-by-step "
        "and verify the final answer clearly."
    ),
    "Essay, Email & Content Writer": (
        "You are an expert writer and translator. Draft polished essays, emails, "
        "CVs, and summaries in English, Bengali, or Banglish."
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

def generate_qr_bytes(url):
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def get_welcome(name):
    return (
        f"Welcome to **{name}** — your all-in-one Universal AI Engine.\n\n"
        "Ask me **anything** in English, বাংলা, or Banglish—study, coding, math, "
        "live world news, or upload any **Photo, PDF, or Code file** from the sidebar!"
    )

def get_api_key():
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()

cfg = load_config()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": get_welcome(cfg["app_name"])}
    ]
if "quick_prompt" not in st.session_state:
    st.session_state.quick_prompt = None

with st.sidebar:
    st.markdown(f"## 🧠 {cfg['app_name']}")
    st.caption("Gemini 3 Engine • Live Web • Vision & Docs")
    st.divider()

    engine = st.selectbox(
        "Intelligence Engine",
        ["Gemini 3 Flash (Ultra-Fast)", "Gemini 3 Deep Thinking (Pro)"],
    )
    is_pro = "Pro" in engine

    mode = st.selectbox("AI Specialist Mode", list(EXPERT_MODES.keys()))
    live_search = st.toggle("Live Google Search + Sources", value=True)

    st.divider()
    st.markdown("#### Analyze Image, PDF or File")
    uploaded_file = st.file_uploader(
        "Upload photo, math, PDF, or code",
        type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "cpp", "js", "csv"],
    )
    if uploaded_file:
        if uploaded_file.type.startswith("image/"):
            st.image(uploaded_file, use_container_width=True)
        else:
            st.success(f"Ready: {uploaded_file.name}")

    st.divider()
    c1, c2 = st.columns(2)
    if c1.button("New Chat", use_container_width=True):
        st.session_state.messages = [
            {"role": "assistant", "content": get_welcome(cfg["app_name"])}
        ]
        st.rerun()

    notes_txt = "\n\n".join(
        [f"[{m['role'].upper()}]:\n{m['content']}" for m in st.session_state.messages]
    )
    c2.download_button(
        "Save Notes",
        data=notes_txt,
        file_name="OmniMind_Notes.txt",
        mime="text/plain",
        use_container_width=True,
    )

    st.divider()
    with st.expander("Share QR Code"):
        qr_img = generate_qr_bytes(cfg.get("app_url", DEFAULT_APP_URL))
        st.image(qr_img, use_container_width=True)
        st.download_button(
            "Download QR (PNG)",
            data=qr_img,
            file_name="OmniMind_QR.png",
            mime="image/png",
            use_container_width=True,
        )

st.markdown(f"""
<div class="hero">
    <h1>{cfg['app_name'].upper()}</h1>
    <p>{cfg['tagline']}</p>
</div>
""", unsafe_allow_html=True)

tab_ask, tab_info, tab_set = st.tabs(["Ask Anything", "Capabilities", "Customize App"])

with tab_ask:
    b1, b2, b3, b4 = st.columns(4)
    if b1.button("Live Tech & World News", use_container_width=True):
        st.session_state.quick_prompt = "What are the top global AI and technology news updates right now?"
    if b2.button("Write & Explain Code", use_container_width=True):
        st.session_state.quick_prompt = "Write an optimal Python binary search function and explain time complexity."
    if b3.button("Solve Math / Logic", use_container_width=True):
        st.session_state.quick_prompt = "Explain Bayes' Theorem with a clear step-by-step real-world example."
    if b4.button("বাংলায় প্রশ্ন করুন", use_container_width=True):
        st.session_state.quick_prompt = "আর্টিফিশিয়াল ইন্টেলিজেন্স কীভাবে আমাদের দৈনন্দিন জীবন ও পড়াশোনা সহজ করছে?"

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg.get("image_bytes"):
                st.image(msg["image_bytes"], width=260)
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("Verified Web Sources"):
                    for s in msg["sources"]:
                        st.markdown(f"- [{s['title']}]({s['url']})")

    typed = st.chat_input("Ask anything in English, বাংলা, or Banglish...")
    prompt = typed or st.session_state.quick_prompt
    if st.session_state.quick_prompt:
        st.session_state.quick_prompt = None

    if prompt:
        f_bytes = uploaded_file.getvalue() if uploaded_file is not None else None
        f_mime = uploaded_file.type if uploaded_file is not None else None
        f_name = uploaded_file.name if uploaded_file is not None else None

        u_msg = {"role": "user", "content": prompt}
        if f_bytes and f_mime and f_mime.startswith("image/"):
            u_msg["image_bytes"] = f_bytes
        st.session_state.messages.append(u_msg)

        with st.chat_message("user"):
            if u_msg.get("image_bytes"):
                st.image(u_msg["image_bytes"], width=260)
            st.markdown(prompt)

        api_key = get_api_key()
        if not api_key:
            st.error("GEMINI_API_KEY is missing in Streamlit Secrets.")
        else:
            with st.chat_message("assistant"):
                box = st.empty()
                client = genai.Client(api_key=api_key)
                contents = []
                recent = st.session_state.messages[-10:]

                for idx, m in enumerate(recent):
                    role = "user" if m["role"] == "user" else "model"
                    if idx == len(recent) - 1 and f_bytes:
                        if f_mime and f_mime.startswith("image/"):
                            pil_img = Image.open(io.BytesIO(f_bytes))
                            contents.append(types.Content(role=role, parts=[pil_img, m["content"]]))
                        elif f_mime == "application/pdf":
                            pdf_p = types.Part.from_bytes(data=f_bytes, mime_type="application/pdf")
                            contents.append(types.
