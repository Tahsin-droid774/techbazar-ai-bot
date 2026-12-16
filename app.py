import os, io, json
import streamlit as st
import qrcode
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from google import genai
from google.genai import types

st.set_page_config(page_title="OmniMind AI", page_icon="🧠", layout="wide")
st.markdown("<style>.stApp{background:linear-gradient(135deg,#090d16,#1e1b4b);color:#f8fafc;}.hero{background:#1e293b;border:1px solid #6366f1;border-radius:14px;padding:14px 20px;margin-bottom:12px;}.hero h1{margin:0;color:#a5b4fc;font-size:24px;}.hero p{margin:4px 0 0;color:#cbd5e1;font-size:12px;}</style>", unsafe_allow_html=True)

CFG, URL = "app_config.json", "https://techbazar-ai-bot-8wpxyga9ggtwjdccat2kmb.streamlit.app"

def load_cfg():
    b = {"name": "OmniMind AI", "tag": "Continuous AI Chat • Image Studio • PPTX Maker", "url": URL}
    if os.path.exists(CFG):
        try:
            d = json.load(open(CFG))
            b["name"] = d.get("name") or d.get("app_name") or b["name"]
            b["tag"] = d.get("tag") or d.get("tagline") or b["tag"]
            b["url"] = d.get("url") or d.get("app_url") or b["url"]
        except Exception:
            pass
    return b

def get_keys(u=""):
    ks = [u.strip()] if u and u.strip() else []
    try:
        for k in ["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4"]:
            if k in st.secrets and str(st.secrets[k]).strip() not in ks:
                ks.append(str(st.secrets[k]).strip())
    except Exception:
        pass
    return [x for x in ks if x]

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
    out = []
    for x in pri + live:
        if x not in out: out.append(x)
    return out

def build_pptx(slides, dark=True):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    bg = RGBColor(15, 23, 42) if dark else RGBColor(248, 250, 252)
    tc = RGBColor(129, 140, 248) if dark else RGBColor(30, 27, 75)
    bc = RGBColor(241, 245, 249) if dark else RGBColor(30, 41, 59)
    for i, s in enumerate(slides):
        sl = prs.slides.add_slide(prs.slide_layouts[6])
        sl.background.fill.solid()
        sl.background.fill.fore_color.rgb = bg
        p = sl.shapes.add_textbox(Inches(0.8), Inches(0.6), Inches(11.7), Inches(1.2)).text_frame.paragraphs[0]
        p.text, p.font.size, p.font.bold, p.font.color.rgb = s.get("title", f"Slide {i+1}"), Pt(32 if i==0 else 26), True, tc
        bf = sl.shapes.add_textbox(Inches(0.9), Inches(2.0), Inches(11.5), Inches(4.8)).text_frame
        bf.word_wrap = True
        for bi, ln in enumerate(s.get("bullets", [])):
            bp = bf.paragraphs[0] if bi == 0 else bf.add_paragraph()
            bp.text, bp.font.size, bp.font.color.rgb, bp.space_after = (f"• {ln}" if i > 0 else ln), Pt(20), bc, Pt(12)
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()

cfg = load_cfg()
w_msg = f"Welcome to **{cfg['name']}**! Ask follow-up questions freely, generate **AI Images**, or build **PowerPoint (.pptx)** slides!"
if "messages" not in st.session_state: st.session_state.messages = [{"role": "assistant", "content": w_msg}]
if "qp" not in st.session_state: st.session_state.qp = None
if "doc" not in st.session_state: st.session_state.doc = None

with st.sidebar:
    st.markdown(f"## 🧠 {cfg['name']}")
    eng = st.selectbox("Engine", ["Gemini 3.5 Flash-Lite (Fast)", "Gemini 3.5 Pro (Deep)"])
    role = st.selectbox("Mode", ["Universal Genius", "Study Mentor", "Code Architect", "Math Solver", "Writer"])
    depth = st.selectbox("Length", ["Auto (Match Question)", "Short & Direct", "Deep & Detailed"])
    web = st.toggle("Live Web Search", value=False)
    up = st.file_uploader("Upload Image/PDF/Code", type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "cpp", "js"])
    if up: st.session_state.doc = {"name": up.name, "type": up.type, "bytes": up.getvalue()}
    if st.session_state.doc:
        st.success(f"Loaded: {st.session_state.doc['name']}")
        if st.button("Clear File", use_container_width=True):
            st.session_state.doc = None
            st.rerun()
    if st.button("New Chat", use_container_width=True):
        st.session_state.messages = [{"role": "assistant", "content": w_msg}]
        st.session_state.doc = None
        st.rerun()
    u_key = st.text_input("Backup API Key (Optional)", type="password")
    with st.expander("QR Code"):
        qr = qrcode.make(cfg["url"])
        qb = io.BytesIO()
        qr.save(qb, format="PNG")
        st.image(qb.getvalue(), use_container_width=True)

st.markdown(f"<div class='hero'><h1>{cfg['name'].upper()}</h1><p>{cfg['tag']}</p></div>", unsafe_allow_html=True)
t1, t2, t3, t4 = st.tabs(["💬 AI Chat", "🎨 Image Studio", "📊 PPTX Maker", "⚙️ Settings"])

with t1:
    for m in st.session_state.messages:
        with st.chat_message(m["role"]): st.markdown(m["content"])
    if len(st.session_state.messages) > 1 and st.session_state.messages[-1]["role"] == "assistant":
        b1, b2, b3 = st.columns(3)
        if b1.button("➡️ Continue", use_container_width=True): st.session_state.qp = "Continue from where you stopped."
        if b2.button("💡 Examples", use_container_width=True): st.session_state.qp = "Give practical examples for your previous answer."
        if b3.button("⚡ Summarize", use_container_width=True): st.session_state.qp = "Summarize our conversation so far."

    prompt = st.chat_input("Ask anything...") or st.session_state.qp
    st.session_state.qp = None
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"): st.markdown(prompt)
        keys = get_keys(u_key)
        if not keys: st.error("Missing GEMINI_API_KEY in Secrets.")
        else:
            with st.chat_message("assistant"):
                box = st.empty()
                hist, doc, contents = st.session_state.messages[-40:], st.session_state.doc, []
                for i, m in enumerate(hist):
                    r = "user" if m["role"] == "user" else "model"
                    if i == len(hist) - 1 and doc:
                        if doc["type"].startswith("image/"): contents.append(types.Content(role=r, parts=[Image.open(io.BytesIO(doc["bytes"])), m["content"]]))
                        elif doc["type"] == "application/pdf": contents.append(types.Content(role=r, parts=[types.Part.from_bytes(data=doc["bytes"], mime_type="application/pdf"), m["content"]]))
                        else: contents.append(types.Content(role=r, parts=[types.Part.from_text(text=f"File {doc['name']}:\n{doc['bytes'].decode('utf-8','replace')[:25000]}\n\nQ: {m['content']}")]))
                    else: contents.append(types.Content(role=r, parts=[types.Part.from_text(text=m["content"])]))
                lr = "Be concise." if "Short" in depth else ("Give deep details." if "Deep" in depth else "Match user intent: brief for short questions, detailed for complex ones.")
                sys = f"You are {cfg['name']} ({role}). Track full chat history and continue seamlessly on follow-ups. Reply in user's language. {lr}"
                reply, ok = "", False
                for k in keys:
                    if ok: break
                    cl = genai.Client(api_key=k)
                    for mid in get_models(cl, "Pro" in eng):
                        if ok: break
                        for tm in ([[{"google_search": {}}], None] if web else [None]):
                            try:
                                reply = ""
                                for ch in cl.models.generate_content_stream(model=mid, contents=contents, config=types.GenerateContentConfig(system_instruction=sys, tools=tm, temperature=0.4)):
                                    if ch.text:
                                        reply += ch.text
                                        box.markdown(reply + "▌")
                                if reply.strip(): ok = True; break
                            except Exception: pass
                if ok:
                    box.markdown(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                    st.rerun()
                else: st.warning("Rate limit reached. Wait 30s or add backup keys in Secrets.")

with t2:
    ip = st.text_area("Describe image:", placeholder="e.g. Futuristic smart city in Dhaka at night, 8k")
    rt = st.selectbox("Ratio", ["1:1", "16:9", "9:16", "4:3"])
    if st.button("Generate Image", use_container_width=True):
        keys = get_keys(u_key)
        if img_p := ip.strip():
            if keys:
                with st.spinner("Generating..."):
                    ok_i = False
                    for k in keys:
                        if ok_i: break
                        cl = genai.Client(api_key=k)
                        for im in ["imagen-3.0-generate-002", "imagen-3.0-fast-generate-001"]:
                            try:
                                res = cl.models.generate_images(model=im, prompt=img_p, config=types.GenerateImagesConfig(number_of_images=1, aspect_ratio=rt))
                                for g in res.generated_images:
                                    st.image(g.image.image_bytes, use_container_width=True)
                                    st.download_button("Download PNG", data=g.image.image_bytes, file_name="OmniMind.png", mime="image/png", use_container_width=True)
                                    ok_i = True; break
                            except Exception: pass
                    if not ok_i: st.warning("Imagen requires billing/quota enabled on your Gemini API key.")

with t3:
    tp = st.text_input("Presentation Topic:", placeholder="e.g. Future of AI")
    c1, c2, c3 = st.columns(3)
    ns = c1.slider("Slides", 3, 12, 6)
    lg = c2.selectbox("Language", ["English", "Bengali"])
    th = c3.selectbox("Theme", ["Dark Tech", "Clean Light"])
    if st.button("Generate PPTX", use_container_width=True):
        keys = get_keys(u_key)
        if tp.strip() and keys:
            with st.spinner("Building slides..."):
                pp = f'Create a {ns}-slide presentation on "{tp}" in {lg}. Return ONLY raw JSON list: [{{"title":"Title","bullets":["Point 1","Point 2"]}}].'
                ok_p = False
                for k in keys:
                    if ok_p: break
                    cl = genai.Client(api_key=k)
                    for mid in get_models(cl):
                        try:
                            raw = cl.models.generate_content(model=mid, contents=pp).text.strip().replace("```json","").replace("```","").strip()
                            sj = json.loads(raw)
                            pb = build_pptx(sj, dark=(th=="Dark Tech"))
                            st.success(f"Created {len(sj)} slides!")
                            for i, sl in enumerate(sj):
                                with st.expander(f"Slide {i+1}: {sl.get('title','')}"):
                                    for b in sl.get("bullets", []): st.markdown(f"- {b}")
                            st.download_button("⬇️ Download .pptx", data=pb, file_name="OmniMind_Slides.pptx", use_container_width=True)
                            ok_p = True; break
                        except Exception: pass
                if not ok_p: st.error("Try again in 15s.")

with t4:
    with st.form("cf"):
        nn = st.text_input("App Name", value=cfg["name"])
        nt = st.text_input("Tagline", value=cfg["tag"])
        nu = st.text_input("App URL", value=cfg["url"])
        if st.form_submit_button("Save"):
            json.dump({"name": nn.strip() or "OmniMind AI", "tag": nt.strip(), "url": nu.strip() or URL}, open(CFG, "w"))
            st.success("Saved!")
            st.rerun()
