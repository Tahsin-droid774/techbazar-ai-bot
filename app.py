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
        "Answer ANY question across science, coding, academics, real-time news
