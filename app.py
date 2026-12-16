import os, io, json
import streamlit as st
import qrcode
from PIL import Image
from google import genai
from google.genai import types

st.set_page_config(page_title="OmniMind AI", page_icon="🧠", layout="wide")
st.markdown("""<style>
.stApp { background: linear-gradient(135deg, #090d16 0%, #1e1b4b 100%); color: #f8fafc; }
.hero { background: #1e293b; border: 1px solid #6366f1; border-radius: 16px; padding: 18px; margin-bottom: 14px; }
.hero h1 { margin: 0; color: #a5b4fc; font-size: 26px; }
.hero p { margin: 4px 0 0; color: #cbd5e1; font-size: 13px; }
</style>""", unsafe_allow_html=True)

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

def get_keys(custom=""):
    keys = [custom.strip()] if custom and custom.strip() else []
    try:
        for k in ["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"]:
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

cfg = load_cfg()
welcome = f"Welcome to **{cfg['name']}** — Ask me **anything** in English, বাংলা, or Banglish, or upload any Photo, PDF, or Code file!"
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": welcome}]
if "qp" not in st.session_state:
    st.session_state.qp = None

with st.sidebar:
    st.markdown(f"## 🧠 {cfg['name']}")
    engine = st.selectbox("AI Engine", ["Gemini 3.5 Flash-Lite (Fast)", "Gemini 3.5 Pro (Deep)"])
    mode = st.selectbox("Expert Mode", ["Universal Genius", "Study Tutor", "Code Architect", "Math Solver", "Writer"])
    depth = st.selectbox("Answer Length", ["Auto (Match Question)", "Short & Direct", "Deep & Detailed"])
    web_on = st.toggle("Live Google Search", value=False)
    up_file = st.file_uploader("Upload Image, PDF, or Code", type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "cpp", "js"])
    if up_file and up_file.type.startswith("image/"):
        st.image(up_file, use_container_width=True)
    if st.button("New Chat", use_container_width=True):
        st.session_state.messages = [{"role": "assistant", "content": welcome}]
        st.rerun()
    with st.expander("Custom API Key"):
        u_key = st.text_input("Gemini Key", type="password")
    with st.expander("QR Code"):
        st.image(make_qr(cfg["url"]), use_container_width=True)

st.markdown(f"<div class='hero'><h1>{cfg['name'].upper()}</h1><p>{cfg['tag']}</p></div>", unsafe_allow_html=True)
t1, t2 = st.tabs(["Ask Anything", "Customize App"])

with t1:
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("🌍 AI Insights", use_container_width=True):
        st.session_state.qp = "What are the top AI advancements right now?"
    if c2.button("💻 Code Helper", use_container_width=True):
        st.session_state.qp = "Write an optimal Python binary search function."
    if c3.button("🧮 Math Solver", use_container_width=True):
        st.session_state.qp = "Explain Bayes Theorem with an example."
    if c4.button("🇧🇩 বাংলায় প্রশ্ন", use_container_width=True):
        st.session_state.qp = "আর্টিফিশিয়াল ইন্টেলিজেন্স কীভাবে পড়াশোনা বদলে দিচ্ছে?"

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            if m.get("img"):
                st.image(m["img"], width=240)
            st.markdown(m["content"])
            if m.get("src"):
                with st.expander("Sources"):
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
                st.image(um["img"], width=240)
            st.markdown(prompt)

        keys = get_keys(u_key)
        if not keys:
            st.error("Add GEMINI_API_KEY in Streamlit Secrets.")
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
                            contents.append(types.Content(role=r, parts=[types.Part.from_text(text=f"File {fn}:\n{txt}\n\nQ: {m['content']}")]))
                    else:
                        contents.append(types.Content(role=r, parts=[types.Part.from_text(text=m["content"])]))

                if "Short" in depth:
                    l_rule = "Reply concisely in 2-4 crisp sentences or short bullets."
                elif "Deep" in depth:
                    l_rule = "Reply in full detail step-by-step with headings and examples."
                else:
                    l_rule = "Match the user's question: if asked briefly or simply, give a concise direct answer; if asked in detail or complex, give a thorough step-by-step explanation."

                sys_msg = f"You are {cfg['name']}, an all-knowing AI ({mode}). Reply in the user's language. {l_rule}"
                t_modes = [[{"google_search": {}}], None] if web_on else [None]
                reply, srcs, ok = "", [], False

                for k in keys:
                    if ok:
                        break
                    client = genai.Client(api_key=k)
                    for mid in get_models(client, pro=("Pro" in engine)):
                        if ok:
                            break
                        for tm in t_modes:
                            try:
                                reply, srcs, seen = "", [], set()
                                res = client.models.generate_content_stream(
                                    model=mid, contents=contents,
                                    config=types.GenerateContentConfig(system_instruction=sys_msg, tools=tm, temperature=0.4),
                                )
                                for ch in res:
                                    if ch.text:
                                        reply += ch.text
                                        box.markdown(reply + "▌")
                                    try:
                                        gm = getattr(ch.candidates[0], "grounding_metadata", None)
                                        for gc in getattr(gm, "grounding_chunks", None) or []:
                                            w = getattr(gc, "web", None)
                                            if w and w.uri not in seen:
                                                seen.add(w.uri)
                                                srcs.append({"t": getattr(w, "title", None) or w.uri, "u": w.uri})
                                    except Exception:
                                        pass
                                if reply.strip():
                                    ok = True
                                    break
                            except Exception:
                                pass

                if ok:
                    box.markdown(reply)
                    if srcs:
                        with st.expander("Sources"):
                            for s in srcs[:5]:
                                st.markdown(f"- [{s['t']}]({s['u']})")
                    st.session_state.messages.append({"role": "assistant", "content": reply, "src": srcs[:5]})
                else:
                    st.warning("Rate limit reached. Wait 30s or add a fresh API Key in sidebar.")

with t2:
    with st.form("cfg_f"):
        nn = st.text_input("App Name", value=cfg["name"])
        nt = st.text_input("Tagline", value=cfg["tag"])
        nu = st.text_input("App URL", value=cfg["url"])
        if st.form_submit_button("Save"):
            save_cfg({"name": nn.strip() or "OmniMind AI", "tag": nt.strip(), "url": nu.strip() or DEFAULT_URL})
            st.success("Updated!")
            st.rerun()
