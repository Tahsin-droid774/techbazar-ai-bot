import os, io, json
import streamlit as st
import qrcode
from PIL import Image
from google import genai
from google.genai import types

st.set_page_config(page_title="OmniMind AI | Pro Super-Engine", page_icon="🧠", layout="wide")
st.markdown("""<style>
.stApp { background: radial-gradient(circle at 12% 12%, #1e1b4b 0%, #090d16 48%, #020617 100%); color: #f8fafc; }
.hero { background: linear-gradient(125deg, #312e81 0%, #0f172a 60%, #164e63 100%); border: 1px solid #6366f1; border-radius: 18px; padding: 18px 24px; margin-bottom: 14px; }
.hero h1 { margin: 0; color: #a5b4fc; font-size: 28px; }
.hero p { margin: 4px 0 0; color: #cbd5e1; font-size: 13px; }
</style>""", unsafe_allow_html=True)

CFG_FILE = "app_config.json"
DEFAULT_URL = "https://techbazar-ai-bot-8wpxyga9ggtwjdccat2kmb.streamlit.app"

def load_cfg():
    base = {"name": "OmniMind AI", "tag": "Continuous Memory • Deep Reasoning • Vision, PDF & Code Super-Engine", "url": DEFAULT_URL}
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

cfg = load_cfg()
welcome = f"Welcome to **{cfg['name']}**! I remember our entire conversation—ask follow-up questions freely without repeating yourself, or upload any **Photo, PDF, or Code** for continuous deep analysis."

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": welcome}]
if "qp" not in st.session_state:
    st.session_state.qp = None
if "active_doc" not in st.session_state:
    st.session_state.active_doc = None

with st.sidebar:
    st.markdown(f"## 🧠 {cfg['name']}")
    st.caption(f"Active Context: {len(st.session_state.messages)} messages in memory")
    engine = st.selectbox("AI Engine", ["Gemini 3.5 Flash-Lite (Ultra-Fast)", "Gemini 3.5 Pro (Deep Reasoning)"])
    mode = st.selectbox("AI Super-Role", ["All-in-One Genius", "Study & Research Mentor", "Senior Code Architect", "Math & Logic Solver", "Writer & Translator", "Business & Career Strategist"])
    depth = st.selectbox("Answer Style", ["Auto (Match Question)", "Short & Direct", "Deep & Step-by-Step"])
    web_on = st.toggle("Live Web Search (Auto-Fallback)", value=False)

    st.divider()
    up_file = st.file_uploader("Persistent File Memory (Image/PDF/Code)", type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "cpp", "js", "csv"])
    if up_file:
        st.session_state.active_doc = {"name": up_file.name, "type": up_file.type, "bytes": up_file.getvalue()}
    if st.session_state.active_doc:
        doc = st.session_state.active_doc
        st.success(f"In Memory: `{doc['name']}`")
        if doc["type"].startswith("image/"):
            st.image(doc["bytes"], use_container_width=True)
        if st.button("Clear Attached File", use_container_width=True):
            st.session_state.active_doc = None
            st.rerun()

    st.divider()
    c_a, c_b = st.columns(2)
    if c_a.button("New Session", use_container_width=True):
        st.session_state.messages = [{"role": "assistant", "content": welcome}]
        st.session_state.active_doc = None
        st.rerun()
    full_log = "\n\n".join([f"[{m['role'].upper()}]:\n{m['content']}" for m in st.session_state.messages])
    c_b.download_button("Export Chat", data=full_log, file_name="OmniMind_Session.txt", mime="text/plain", use_container_width=True)

    with st.expander("Add Extra API Keys (For 6-7h Heavy Use)"):
        u_key = st.text_input("Paste Backup Gemini Key", type="password")
    with st.expander("Share QR Code"):
        st.image(make_qr(cfg["url"]), use_container_width=True)

st.markdown(f"<div class='hero'><h1>{cfg['name'].upper()}</h1><p>{cfg['tag']}</p></div>", unsafe_allow_html=True)
t1, t2 = st.tabs(["Continuous AI Workspace", "Customize App"])

with t1:
    for idx, m in enumerate(st.session_state.messages):
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("src"):
                with st.expander("Verified Sources"):
                    for s in m["src"]:
                        st.markdown(f"- [{s['t']}]({s['u']})")

    if len(st.session_state.messages) > 1 and st.session_state.messages[-1]["role"] == "assistant":
        f1, f2, f3 = st.columns(3)
        if f1.button("➡️ Continue / এর পরের অংশ বলো", use_container_width=True):
            st.session_state.qp = "Continue from exactly where you stopped and go deeper into the next step."
        if f2.button("💡 Give Practical Examples / উদাহরণ দাও", use_container_width=True):
            st.session_state.qp = "Give clear, real-world practical examples based on your previous explanation."
        if f3.button("⚡ Summarize / সংক্ষেপে মূল কথা", use_container_width=True):
            st.session_state.qp = "Summarize our discussion so far into crisp bullet points."

    prompt = st.chat_input("Ask anything — follow-ups remember everything we discussed...") or st.session_state.qp
    st.session_state.qp = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        keys = get_keys(u_key)
        if not keys:
            st.error("Add GEMINI_API_KEY in Streamlit Secrets.")
        else:
            with st.chat_message("assistant"):
                box = st.empty()
                contents = []
                # Keep up to 40 recent turns in active context for 6-7h continuous sessions
                history = st.session_state.messages[-40:]
                doc = st.session_state.active_doc

                for i, m in enumerate(history):
                    r = "user" if m["role"] == "user" else "model"
                    if i == len(history) - 1 and doc:
                        if doc["type"].startswith("image/"):
                            contents.append(types.Content(role=r, parts=[Image.open(io.BytesIO(doc["bytes"])), m["content"]]))
                        elif doc["type"] == "application/pdf":
                            contents.append(types.Content(role=r, parts=[types.Part.from_bytes(data=doc["bytes"], mime_type="application/pdf"), m["content"]]))
                        else:
                            txt = doc["bytes"].decode("utf-8", errors="replace")[:25000]
                            contents.append(types.Content(role=r, parts=[types.Part.from_text(text=f"Persistent File ({doc['name']}):\n{txt}\n\nUser Question: {m['content']}")]))
                    else:
                        contents.append(types.Content(role=r, parts=[types.Part.from_text(text=m["content"])]))

                if "Short" in depth:
                    l_rule = "Be concise and direct (2-4 crisp sentences or short bullets)."
                elif "Deep" in depth:
                    l_rule = "Provide a comprehensive, step-by-step deep dive with clear headings and examples."
                else:
                    l_rule = "Match the user's intent: give concise answers for quick questions, and deep step-by-step explanations when details or complex tasks are requested."

                sys_msg = (
                    f"You are {cfg['name']}, an elite AI assistant ({mode}). "
                    "CONTINUOUS MEMORY RULE: Always track the full conversation history. "
                    "When the user asks a follow-up question (like 'explain more', 'next step', 'why?', 'in Python', 'এর পরের ধাপ কী?'), "
                    "NEVER ask them to repeat the topic—continue seamlessly from the exact context of your previous answers. "
                    f"Reply in the exact language the user uses (English, Bengali, or Banglish). {l_rule}"
                )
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
                        with st.expander("Verified Sources"):
                            for s in srcs[:5]:
                                st.markdown(f"- [{s['t']}]({s['u']})")
                    st.session_state.messages.append({"role": "assistant", "content": reply, "src": srcs[:5]})
                    st.rerun()
                else:
                    st.warning("API rate limit reached. Add backup keys in Streamlit Secrets (GEMINI_API_KEY_2, GEMINI_API_KEY_3) for unlimited 6-7h sessions!")

with t2:
    with st.form("cfg_f"):
        nn = st.text_input("App Name", value=cfg["name"])
        nt = st.text_input("Tagline", value=cfg["tag"])
        nu = st.text_input("App URL", value=cfg["url"])
        if st.form_submit_button("Save"):
            save_cfg({"name": nn.strip() or "OmniMind AI", "tag": nt.strip(), "url": nu.strip() or DEFAULT_URL})
            st.success("Updated!")
            st.rerun()
