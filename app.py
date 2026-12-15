import os, io, json
import streamlit as st
import qrcode
from PIL import Image
from google import genai
from google.genai import types

st.set_page_config(page_title="OmniMind AI", page_icon="🧠", layout="wide")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #090d16 0%, #1e1b4b 100%); color: #f8fafc; }
.hero { background: #1e293b; border: 1px solid #6366f1; border-radius: 16px; padding: 20px; margin-bottom: 16px; }
.hero h1 { margin: 0; color: #a5b4fc; font-size: 28px; }
.hero p { margin: 4px 0 0; color: #cbd5e1; font-size: 13px; }
</style>
""", unsafe_allow_html=True)

CFG_FILE = "app_config.json"
DEFAULT_URL = "https://techbazar-ai-bot-8wpxyga9ggtwjdccat2kmb.streamlit.app"

def load_cfg():
    base = {"name": "OmniMind AI", "tag": "One Platform. Every Answer. Ask Anything!", "url": DEFAULT_URL}
    if os.path.exists(CFG_FILE):
        try:
            with open(CFG_FILE, "r") as f:
                d = json.load(f)
                base["name"] = d.get("name") or d.get("app_name") or base["name"]
                base["tag"] = d.get("tag") or d.get("tagline") or base["tag"]
                base["url"] = d.get("url") or d.get("app_url") or base["url"]
        except Exception:
            pass
    return base

def save_cfg(c):
    with open(CFG_FILE, "w") as f:
        json.dump(c, f)

def make_qr(url):
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    buf = io.BytesIO()
    qr.make_image(fill_color="black", back_color="white").save(buf, format="PNG")
    return buf.getvalue()

def get_all_keys(custom_key=""):
    keys = []
    if custom_key and custom_key.strip():
        keys.append(custom_key.strip())
    try:
        for k_name in ["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"]:
            if k_name in st.secrets and str(st.secrets[k_name]).strip():
                val = str(st.secrets[k_name]).strip()
                if val not in keys:
                    keys.append(val)
    except Exception:
        pass
    env_k = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_k and env_k not in keys:
        keys.append(env_k)
    return keys

def get_working_models(client, prefer_pro=False):
    primary = (
        ["gemini-3.5-pro", "gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3-pro", "gemini-3-flash"]
        if prefer_pro
        else ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.5-pro", "gemini-3-flash"]
    )
    live_list = []
    try:
        for m in client.models.list():
            name = getattr(m, "name", "").replace("models/", "")
            if ("gemini-3" in name or "gemini-4" in name) and "embedding" not in name and "imagen" not in name:
                live_list.append(name)
    except Exception:
        pass
    final = []
    for x in primary + live_list:
        if x not in final:
            final.append(x)
    return final

cfg = load_cfg()
welcome_txt = f"Welcome to **{cfg['name']}** — Ask me **anything** in English, বাংলা, or Banglish, or upload any Photo, PDF, or Code file!"

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": welcome_txt}]
if "qp" not in st.session_state:
    st.session_state.qp = None

with st.sidebar:
    st.markdown(f"## 🧠 {cfg['name']}")
    engine = st.selectbox("AI Engine", ["Gemini 3.5 Flash-Lite (Ultra-Fast)", "Gemini 3.5 Pro (Deep Reasoning)"])
    mode = st.selectbox("Expert Mode", ["Universal Genius", "Study & Exam Tutor", "Code Architect", "Math Solver", "Writer & Translator"])
    depth_pref = st.selectbox(
        "Answer Length",
        [
            "Auto (Match Question Style)",
            "Short & Direct (To the Point)",
            "Deep & Detailed (Step-by-Step)",
        ],
    )
    web_on = st.toggle("Live Google Search (Auto-Fallback)", value=False)
    up_file = st.file_uploader("Upload Image, PDF, or Code", type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "cpp", "js"])
    if up_file and up_file.type.startswith("image/"):
        st.image(up_file, use_container_width=True)
    if st.button("New Chat", use_container_width=True):
        st.session_state.messages = [{"role": "assistant", "content": welcome_txt}]
        st.rerun()
    with st.expander("Custom API Key (Optional)"):
        user_api_key = st.text_input("Paste Gemini Key", type="password")
    with st.expander("QR Code"):
        st.image(make_qr(cfg["url"]), use_container_width=True)

st.markdown(f"<div class='hero'><h1>{cfg['name'].upper()}</h1><p>{cfg['tag']}</p></div>", unsafe_allow_html=True)

tab1, tab2 = st.tabs(["Ask Anything", "Customize App"])

with tab1:
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("🌍 Tech & AI Insights", use_container_width=True):
        st.session_state.qp = "What are the most important advancements in AI and software engineering?"
    if c2.button("💻 Code Helper", use_container_width=True):
        st.session_state.qp = "Write an optimal Python binary search function with explanation."
    if c3.button("🧮 Math Solver", use_container_width=True):
        st.session_state.qp = "Explain Bayes Theorem with a clear step-by-step example."
    if c4.button("🇧🇩 বাংলায় প্রশ্ন", use_container_width=True):
        st.session_state.qp = "আর্টিফিশিয়াল ইন্টেলিজেন্স কীভাবে পড়াশোনা ও ক্যারিয়ার বদলে দিচ্ছে?"

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            if m.get("img"):
                st.image(m["img"], width=250)
            st.markdown(m["content"])
            if m.get("src"):
                with st.expander("Verified Sources"):
                    for s in m["src"]:
                        st.markdown(f"- [{s['t']}]({s['u']})")

    prompt = st.chat_input("Ask anything — short or detailed...") or st.session_state.qp
    st.session_state.qp = None

    if prompt:
        fb = up_file.getvalue() if up_file else None
        fm = up_file.type if up_file else None
        fn = up_file.name if up_file else None

        um = {"role": "user", "content": prompt}
        if fb and fm and fm.startswith("image/"):
            um["img"] = fb
        st.session_state.messages.append(um)

        with st.chat_message("user"):
            if um.get("img"):
                st.image(um["img"], width=250)
            st.markdown(prompt)

        keys = get_all_keys(user_api_key)
        if not keys:
            st.error("API Key missing. Add GEMINI_API_KEY in Streamlit Secrets.")
        else:
            with st.chat_message("assistant"):
                box = st.empty()
                contents = []
                recent = st.session_state.messages[-8:]
                for i, m in enumerate(recent):
                    r = "user" if m["role"] == "user" else "model"
                    if i == len(recent) - 1 and fb:
                        if fm and fm.startswith("image/"):
                            contents.append(types.Content(role=r, parts=[Image.open(io.BytesIO(fb)), m["content"]]))
                        elif fm == "application/pdf":
                            contents.append(types.Content(role=r, parts=[types.Part.from_bytes(data=fb, mime_type="application/pdf"), m["content"]]))
                        else:
                            txt = fb.decode("utf-8", errors="replace")[:20000]
                            contents.append(types.Content(role=r, parts=[types.Part.from_text(text=f"File {fn}:\n{txt}\n\nQuestion: {m['content']}")]))
                    else:
                        contents.append(types.Content(role=r, parts=[types.Part.from_text(text=m["content"])]))

                if "Short" in depth_pref:
                    length_rule = "Keep your answer concise, crisp, and strictly to-the-point (2-4 sentences or short bullets) unless code is requested."
                elif "Deep" in depth_pref:
                    length_rule = "Provide a comprehensive, in-depth, step-by-step explanation with clear headings, examples, and full context."
                else:
                    length_rule = (
                        "ADAPTIVE RESPONSE LENGTH: Carefully match the user's intent and question depth. "
                        "If the user asks a quick/simple question or asks for a short answer ('short', 'brief', 'সংক্ষেপে', 'এক কথায়'), reply concisely and directly without fluff. "
                        "If the user asks for details ('in detail', 'explain', 'বিস্তারিত', 'বুঝিয়ে বলো') or asks a complex coding/math/analytical question, give a thorough, well-structured, step-by-step answer with examples."
                    )

                sys_msg = (
                    f"You are {cfg['name']}, an all-knowing AI ({mode}). "
                    f"Reply in the exact language the user used (English, Bengali, or Banglish). "
                    f"{length_rule}"
                )
                tool_modes = [[{"google_search": {}}], None] if web_on else [None]

                reply, srcs, ok = "", [], False
                for api_k in keys:
                    if ok:
                        break
                    client = genai.Client(api_key=api_k)
                    models = get_working_models(client,
