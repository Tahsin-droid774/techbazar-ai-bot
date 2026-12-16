import os, io, json
import streamlit as st
import qrcode
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from google import genai
from google.genai import types

st.set_page_config(page_title="OmniMind AI | Super-Suite", page_icon="🧠", layout="wide")
st.markdown("""<style>
.stApp { background: radial-gradient(circle at 12% 12%, #1e1b4b 0%, #090d16 48%, #020617 100%); color: #f8fafc; }
.hero { background: linear-gradient(125deg, #312e81 0%, #0f172a 60%, #164e63 100%); border: 1px solid #6366f1; border-radius: 16px; padding: 16px 22px; margin-bottom: 14px; }
.hero h1 { margin: 0; color: #a5b4fc; font-size: 26px; }
.hero p { margin: 4px 0 0; color: #cbd5e1; font-size: 13px; }
</style>""", unsafe_allow_html=True)

CFG_FILE = "app_config.json"
DEFAULT_URL = "https://techbazar-ai-bot-8wpxyga9ggtwjdccat2kmb.streamlit.app"

def load_cfg():
    base = {"name": "OmniMind AI", "tag": "Continuous AI Chat • Image Studio • Presentation (PPTX) Maker", "url": DEFAULT_URL}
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

def get_keys(custom=""):
    keys = [custom.strip()] if custom and custom.strip() else []
    try:
        for k in ["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4"]:
            if k in st.secrets and str(st.secrets[k]).strip():
                v = str(st.secrets[k]).strip()
                if v not in keys:
                    keys.append(v)
    except Exception:
        pass
    return keys

def get_models(client, pro=False):
    pri = ["gemini-3.5-pro", "gemini-3.5-flash", "gemini-3.5-flash-lite"] if pro else ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.5-pro"]
    live = []
    try:
        for m in client.models.list():
            n = getattr(m, "name", "").replace("models/", "")
            if ("gemini-3" in n or "gemini-4" in n) and "embedding" not in n and "imagen" not in n:
                live.append(n)
    except Exception:
        pass
    res = []
    for x in pri + live:
        if x not in res:
            res.append(x)
    return res

def build_pptx(slides_data, theme="Dark Tech"):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    bg_c = RGBColor(15, 23, 42) if theme == "Dark Tech" else RGBColor(248, 250, 252)
    t_c = RGBColor(129, 140, 248) if theme == "Dark Tech" else RGBColor(30, 27, 75)
    b_c = RGBColor(241, 245, 249) if theme == "Dark Tech" else RGBColor(30, 41, 59)
    for idx, s in enumerate(slides_data):
        sl = prs.slides.add_slide(prs.slide_layouts[6])
        sl.background.fill.solid()
        sl.background.fill.fore_color.rgb = bg_c
        tf = sl.shapes.add_textbox(Inches(0.8), Inches(0.6), Inches(11.7), Inches(1.2)).text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = s.get("title", f"Slide {idx+1}")
        p.font.size = Pt(34 if idx == 0 else 28)
        p.font.bold = True
        p.font.color.rgb = t_c
        bf = sl.shapes.add_textbox(Inches(0.9), Inches(2.0), Inches(11.5), Inches(4.8)).text_frame
        bf.word_wrap = True
        for bi, line in enumerate(s.get("bullets", [])):
            bp = bf.paragraphs[0] if bi == 0 else bf.add_paragraph()
            bp.text = f"• {line}" if idx > 0 else line
            bp.font.size = Pt(22 if idx == 0 else 20)
            bp.font.color.rgb = b_c
            bp.space_after = Pt(14)
    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()

cfg = load_cfg()
welcome = f"Welcome to **{cfg['name']}**! Ask continuous follow-up questions, generate **AI Images**, or create downloadable **PowerPoint Presentations**!"
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": welcome}]
if "qp" not in st.session_state:
    st.session_state.qp = None
if "active_doc" not in st.session_state:
    st.session_state.active_doc = None

with st.sidebar:
    st.markdown(f"## 🧠 {cfg['name']}")
    st.caption(f"Memory: {len(st.session_state.messages)} msgs")
    engine = st.selectbox("AI Engine", ["Gemini 3.5 Flash-Lite (Fast)", "Gemini 3.5 Pro (Deep)"])
    mode = st.selectbox("Super-Role", ["All-in-One Genius", "Study Mentor", "Code Architect", "Math Solver", "Writer"])
    depth = st.selectbox("Answer Style", ["Auto (Match Question)", "Short & Direct", "Deep & Step-by-Step"])
    web_on = st.toggle("Live Web Search", value=False)
    up_file = st.file_uploader("Persistent File (Image/PDF/Code)", type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "cpp", "js", "csv"])
    if up_file:
        st.session_state.active_doc = {"name": up_file.name, "type": up_file.type, "bytes": up_file.getvalue()}
    if st.session_state.active_doc:
        doc = st.session_state.active_doc
        st.success(f"In Memory: `{doc['name']}`")
        if doc["type"].startswith("image/"):
            st.image(doc["bytes"], use_container_width=True)
        if st.button("Clear File", use_container_width=True):
            st.session_state.active_doc = None
            st.rerun()
    c_a, c_b = st.columns(2)
    if c_a.button("New Session", use_container_width=True):
        st.session_state.messages = [{"role": "assistant", "content": welcome}]
        st.session_state.active_doc = None
        st.rerun()
    c_b.download_button("Export Chat", data="\n\n".join([f"[{m['role'].upper()}]: {m['content']}" for m in st.session_state.messages]), file_name="OmniMind_Chat.txt", use_container_width=True)
    with st.expander("Backup API Key"):
        u_key = st.text_input("Paste Gemini Key", type="password")
    with st.expander("QR Code"):
        st.image(make_qr(cfg["url"]), use_container_width=True)

st.markdown(f"<div class='hero'><h1>{cfg['name'].upper()}</h1><p>{cfg['tag']}</p></div>", unsafe_allow_html=True)
t_chat, t_img, t_ppt, t_set = st.tabs(["💬 Continuous AI Chat", "🎨 AI Image Studio", "📊 PPTX Slide Maker", "⚙️ Customize"])

with t_chat:
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    if len(st.session_state.messages) > 1 and st.session_state.messages[-1]["role"] == "assistant":
        f1, f2, f3 = st.columns(3)
        if f1.button("➡️ Continue", use_container_width=True):
            st.session_state.qp = "Continue from where you stopped and explain the next part."
        if f2.button("💡 Examples", use_container_width=True):
            st.session_state.qp = "Give practical real-world examples for your previous explanation."
        if f3.button("⚡ Summarize", use_container_width=True):
            st.session_state.qp = "Summarize our discussion so far in crisp bullet points."

    prompt = st.chat_input("Ask anything...") or st.session_state.qp
    st.session_state.qp = None
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        keys = get_keys(u_key)
        if not keys:
            st.error("Add GEMINI_API_KEY in Secrets.")
        else:
            with st.chat_message("assistant"):
                box = st.empty()
                contents, history, doc = [], st.session_state.messages[-40:], st.session_state.active_doc
                for i, m in enumerate(history):
                    r = "user" if m["role"] == "user" else "model"
                    if i == len(history) - 1 and doc:
                        if doc["type"].startswith("image/"):
                            contents.append(types.Content(role=r, parts=[Image.open(io.BytesIO(doc["bytes"])), m["content"]]))
                        elif doc["type"] == "application/pdf":
                            contents.append(types.Content(role=r, parts=[types.Part.from_bytes(data=doc["bytes"], mime_type="application/pdf"), m["content"]]))
                        else:
                            txt = doc["bytes"].decode("utf-8", errors="replace")[:25000]
                            contents.append(types.Content(role=r, parts=[types.Part.from_text(text=f"File ({doc['name']}):\n{txt}\n\nQ: {m['content']}")]))
                    else:
                        contents.append(types.Content(role=r, parts=[types.Part.from_text(text=m["content"])]))
                l_rule = "Be concise." if "Short" in depth else ("Give deep step-by-step details." if "Deep" in depth else "Match user intent: brief for short questions, detailed for complex ones.")
                sys_msg = f"You are {cfg['name']} ({mode}). Track full conversation history and continue seamlessly on follow-ups. Reply in user's language. {l_rule}"
                reply, ok = "", False
                for k in keys:
                    if ok: break
                    client = genai.Client(api_key=k)
                    for mid in get_models(client, pro=("Pro" in engine)):
                        if ok: break
                        for tm in ([[{"google_search": {}}], None] if web_on else [None]):
                            try:
                                reply = ""
                                res = client.models.generate_content_stream(model=mid, contents=contents, config=types.GenerateContentConfig(system_instruction=sys_msg, tools=tm, temperature=0.4))
                                for ch in res:
                                    if ch.text:
                                        reply += ch.text
                                        box.markdown(reply + "▌")
                                if reply.strip():
                                    ok = True
                                    break
                            except Exception:
                                pass
                if ok:
                    box.markdown(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                    st.rerun()
                else:
                    st.warning("Rate limit reached. Wait 30s or add backup keys in Secrets.")

with t_img:
    st.subheader("🎨 AI Image Studio")
    img_p = st.text_area("Describe image:", placeholder="e.g. Futuristic smart city in Dhaka at night, 8k cinematic")
    ratio = st.selectbox("Aspect Ratio", ["1:1", "16:9", "9:16", "4:3"])
    if st.button("Generate Image", use_container_width=True):
        keys = get_keys(u_key)
        if img_p.strip() and keys:
            with st.spinner("Generating image..."):
                gen_ok = False
                for k in keys:
                    if gen_ok: break
                    client = genai.Client(api_key=k)
                    for im in ["imagen-3.0-generate-002", "imagen-3.0-fast
