import os
import re
import csv
import io
import json
import urllib.parse
from datetime import datetime
import streamlit as st
import qrcode
from google import genai
from google.genai import types

st.set_page_config(page_title="NexGen Gadgets | AI Commerce Suite", layout="wide")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #090d16 0%, #111827 100%); color: #f8fafc; }
.hero {
    background: linear-gradient(90deg, #1e1b4b 0%, #312e81 50%, #0f172a 100%);
    border: 1px solid #6366f1;
    border-radius: 16px;
    padding: 20px 26px;
    margin-bottom: 18px;
    box-shadow: 0 8px 24px rgba(79, 70, 229, 0.2);
}
.hero h1 { margin: 0; font-size: 28px; color: #a5b4fc; letter-spacing: 0.5px; }
.hero p { margin: 6px 0 0; font-size: 13px; color: #cbd5e1; }
div[data-testid="stMetric"] {
    background: #1e293b;
    border: 1px solid #334155;
    border-top: 3px solid #6366f1;
    padding: 14px;
    border-radius: 12px;
}
.prod-card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 14px;
    transition: transform 0.2s;
}
.prod-card h4 { margin: 8px 0 4px; color: #f8fafc; font-size: 17px; }
.prod-price { color: #818cf8; font-size: 18px; font-weight: 700; margin: 4px 0; }
.prod-specs { color: #94a3b8; font-size: 12px; margin-bottom: 8px; }
.badge-in { background: #065f46; color: #6ee7b7; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; }
.badge-out { background: #7f1d1d; color: #fca5a5; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; }
.invoice-box {
    background: #ffffff;
    color: #0f172a;
    border-radius: 12px;
    padding: 20px;
    border-top: 6px solid #4f46e5;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    margin: 10px 0;
}
.login-box { background: #1e293b; border: 1px solid #4f46e5; border-radius: 16px; padding: 28px; text-align: center; margin-top: 20px; }
</style>
""", unsafe_allow_html=True)

PRODUCTS_FILE = "products.csv"
ORDERS_FILE = "orders.csv"
PROMOS_FILE = "promos.json"
SETTINGS_FILE = "store_settings.json"
DEFAULT_APP_URL = "https://techbazar-ai-bot-8wpxyga9ggtwjdccat2kmb.streamlit.app"

DEFAULT_PRODUCTS = [
    {
        "name": "iPhone 18 (128GB)",
        "price": 135000,
        "stock": "In Stock",
        "specs": "A20 Bionic | 6.1\" Super Retina XDR | 1 Year Official Warranty",
        "image_url": "https://images.unsplash.com/photo-1510557880182-3d4d3cba35a5?w=600&q=80",
    },
    {
        "name": "iPhone 18 Pro Max (256GB)",
        "price": 175000,
        "stock": "In Stock",
        "specs": "A20 Pro | 6.9\" ProMotion 120Hz | Titanium Build",
        "image_url": "https://images.unsplash.com/photo-1695048133142-1a20484d2569?w=600&q=80",
    },
    {
        "name": "Samsung Galaxy S26 Ultra",
        "price": 155000,
        "stock": "In Stock",
        "specs": "Snapdragon 8 Elite | 200MP Quad Cam | S-Pen Included",
        "image_url": "https://images.unsplash.com/photo-1610945415295-d9bbf067e59c?w=600&q=80",
    },
    {
        "name": "Apple AirPods Pro 3",
        "price": 28500,
        "stock": "In Stock",
        "specs": "Adaptive ANC | USB-C MagSafe Case | Spatial Audio",
        "image_url": "https://images.unsplash.com/photo-1600294037681-c80b4cb5b434?w=600&q=80",
    },
    {
        "name": "Nothing Watch Pro 2",
        "price": 6800,
        "stock": "Out of Stock",
        "specs": "1.32\" AMOLED | Bluetooth Calling | 11-Day Battery",
        "image_url": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=600&q=80",
    },
]

DEFAULT_PROMOS = [
    {"code": "NEXGEN500", "type": "Flat", "value": 500, "active": True},
    {"code": "WELCOME10", "type": "Percent", "value": 10, "active": True},
]

DEFAULT_SETTINGS = {
    "store_name": "NexGen Gadgets",
    "address": "House 12, Road 5, Dhanmondi, Dhaka",
    "phone": "+880 1411734985",
    "whatsapp": "8801411734985",
    "bkash": "01326365431",
    "nagad": "01326365431 (Personal)",
    "delivery_dhaka": 60,
    "delivery_outside": 120,
    "emi_banks": "City Bank, BRAC Bank, EBL, MTB, LankaBangla (3/6/12 Months 0% EMI on select cards)",
    "exchange_policy": "Bring your old smartphone with box & NID to our Dhanmondi showroom for instant valuation and upgrade.",
    "apk_url": "",
    "app_url": DEFAULT_APP_URL,
}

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

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for k, v in DEFAULT_SETTINGS.items():
                    if k not in data:
                        data[k] = v
                return data
        except Exception:
            pass
    save_settings(DEFAULT_SETTINGS)
    return DEFAULT_SETTINGS.copy()

def save_settings(settings):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)

def load_promos():
    if os.path.exists(PROMOS_FILE):
        try:
            with open(PROMOS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    save_promos(DEFAULT_PROMOS)
    return DEFAULT_PROMOS.copy()

def save_promos(promos):
    with open(PROMOS_FILE, "w", encoding="utf-8") as f:
        json.dump(promos, f, indent=2)

def load_products():
    if not os.path.exists(PRODUCTS_FILE):
        save_products(DEFAULT_PRODUCTS)
        return DEFAULT_PRODUCTS.copy()
    items = []
    with open(PRODUCTS_FILE, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            try:
                items.append({
                    "name": row["name"].strip(),
                    "price": int(float(row["price"])),
                    "stock": row["stock"].strip(),
                    "specs": row.get("specs", "Official Warranty | Authentic Product").strip(),
                    "image_url": row.get("image_url", "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=600&q=80").strip(),
                })
            except Exception:
                continue
    return items

def save_products(items):
    fieldnames = ["name", "price", "stock", "specs", "image_url"]
    with open(PRODUCTS_FILE, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in items:
            writer.writerow({k: item.get(k, "") for k in fieldnames})

def load_orders():
    if not os.path.exists(ORDERS_FILE):
        return []
    orders = []
    with open(ORDERS_FILE, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            orders.append(row)
    return orders

def save_all_orders(orders):
    fieldnames = [
        "order_id", "timestamp", "customer_name", "phone", "address",
        "items", "promo_code", "discount_bdt", "total_bdt", "payment_method", "trx_id", "status"
    ]
    with open(ORDERS_FILE, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for o in orders:
            writer.writerow({k: o.get(k, "") for k in fieldnames})

def save_order(order_dict):
    orders = load_orders()
    orders.append(order_dict)
    save_all_orders(orders)

def build_whatsapp_url(order, cfg):
    wa_num = re.sub(r"\D", "", cfg.get("whatsapp", cfg["phone"]))
    if wa_num.startswith("01"):
        wa_num = "88" + wa_num
    msg = (
        f"Assalamu Alaikum {cfg['store_name']}! New Order Placed:\n"
        f"Order ID: {order['order_id']}\n"
        f"Name: {order['customer_name']}\n"
        f"Phone: {order['phone']}\n"
        f"Items: {order['items']}\n"
        f"Discount: BDT {order.get('discount_bdt', 0)}\n"
        f"Total Payable: BDT {order['total_bdt']}\n"
        f"Payment: {order['payment_method']} (TrxID: {order['trx_id']})\n"
        f"Address: {order['address']}"
    )
    return f"https://wa.me/{wa_num}?text={urllib.parse.quote(msg)}"

def render_html_invoice(order, cfg):
    disc = order.get("discount_bdt", "0")
    promo = order.get("promo_code", "None") or "None"
    return f"""
    <div class="invoice-box">
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:2px solid #e2e8f0; padding-bottom:10px;">
            <div>
                <h2 style="margin:0; color:#312e81;">{cfg['store_name'].upper()}</h2>
                <span style="font-size:12px; color:#64748b;">{cfg['address']} | {cfg['phone']}</span>
            </div>
            <div style="text-align:right;">
                <span style="background:#e0e7ff; color:#3730a3; padding:4px 10px; border-radius:6px; font-weight:700; font-size:13px;">{order['order_id']}</span><br/>
                <span style="font-size:11px; color:#64748b;">{order['timestamp']}</span>
            </div>
        </div>
        <div style="margin:12px 0; font-size:13px; line-height:1.6;">
            <strong>Customer:</strong> {order['customer_name']} &nbsp;|&nbsp; <strong>Phone:</strong> {order['phone']}<br/>
            <strong>Delivery Address:</strong> {order['address']}<br/>
            <strong>Payment:</strong> {order['payment_method']} (TrxID: {order['trx_id']}) &nbsp;|&nbsp; <strong>Status:</strong> {order['status']}
        </div>
        <table style="width:100%; border-collapse:collapse; font-size:13px; margin-top:8px;">
            <tr style="background:#f1f5f9; text-align:left;">
                <th style="padding:8px; border-bottom:1px solid #cbd5e1;">Ordered Items</th>
                <th style="padding:8px; border-bottom:1px solid #cbd5e1;">Promo</th>
                <th style="padding:8px; border-bottom:1px solid #cbd5e1;">Discount</th>
                <th style="padding:8px; border-bottom:1px solid #cbd5e1; text-align:right;">Total Payable</th>
            </tr>
            <tr>
                <td style="padding:8px;">{order['items']}</td>
                <td style="padding:8px;">{promo}</td>
                <td style="padding:8px;">BDT {disc}</td>
                <td style="padding:8px; text-align:right; font-weight:700; color:#312e81; font-size:15px;">BDT {order['total_bdt']}</td>
            </tr>
        </table>
    </div>
    """

def build_system_prompt(products, orders, promos, cfg):
    catalog_lines = "\n".join(
        [f"- {p['name']} | Price: {p['price']:,} BDT | Status: {p['stock']} | Specs: {p['specs']}" for p in products]
    )
    active_promos = "\n".join(
        [
            f"- Code: {pr['code']} -> {pr['value']} {'BDT Flat Off' if pr['type'] == 'Flat' else '% Off'}"
            for pr in promos if pr.get("active")
        ]
    ) or "No active promo codes currently."

    order_lines = "\n".join(
        [
            f"- {o['order_id']} | Customer: {o['customer_name']} | Phone: {o['phone']} | "
            f"Items: {o['items']} | Total: {o['total_bdt']} BDT | Payment: {o['payment_method']} | Status: {o['status']}"
            for o in orders[-40:]
        ]
    ) or "No orders yet."

    return f"""
You are the official AI Sales, EMI & Order Concierge for **{cfg['store_name']}** in Bangladesh.
Respond politely, accurately, and naturally in the exact language the customer uses (English, Bengali, or Banglish).

### STORE INFORMATION
- Showroom: {cfg['address']}
- Hotline / WhatsApp: {cfg['phone']}
- Delivery Charge: Inside Dhaka {cfg['delivery_dhaka']} BDT | Outside Dhaka {cfg['delivery_outside']} BDT
- Payment Methods: Cash on Delivery (COD), bKash ({cfg['bkash']}), Nagad ({cfg['nagad']}), Card at Showroom
- EMI Facilities: {cfg['emi_banks']}
- Phone Exchange Policy: {cfg['exchange_policy']}

### ACTIVE PROMO CODES
{active_promos}

### LIVE PRODUCT CATALOG
{catalog_lines}

### RECENT ORDERS (FOR TRACKING)
{order_lines}

### RULES FOR SALES, EMI, PROMO & ORDERS
1. **Product & Specs Inquiries**: Answer strictly using the Live Product Catalog above. Mention key specs and warranty to help customers decide.
2. **EMI Calculator**: If asked about EMI/installments, calculate monthly payments clearly for 3, 6, and 12 months (Total Price / Months) and mention our supported banks.
3. **Promo Codes**: If a user enters a promo code from Active Promo Codes above, validate it, calculate the exact discount amount, and subtract it from the subtotal before adding delivery charge.
4. **Order Tracking**: If a user shares an Order ID (e.g., NG-1001) or phone number, check Recent Orders and share the exact status.
5. **Placing an Order**: Collect these details before confirming:
   - Product name & quantity
   - Customer's full name
   - Active Bangladeshi mobile number (01XXXXXXXXX)
   - Full delivery address (Inside or Outside Dhaka)
   - Preferred payment method (COD, bKash, or Nagad) & TrxID (if paid)
6. **Order Confirmation Output**: Once confirmed, output this exact hidden JSON tag at the VERY END of your response (never mention or explain this tag):
   <NEW_ORDER>{{"customer_name": "...", "phone": "...", "address": "...", "items": "...", "promo_code": "NONE", "discount_bdt": 0, "total_bdt": 135060, "payment_method": "COD", "trx_id": "N/A"}}</NEW_ORDER>
"""

def process_order_tag(reply_text):
    match = re.search(r"<NEW_ORDER>(.*?)</NEW_ORDER>", reply_text, re.DOTALL)
    clean_text = re.sub(r"<NEW_ORDER>.*?</NEW_ORDER>", "", reply_text, flags=re.DOTALL).strip()
    if not match:
        return clean_text, None
    try:
        data = json.loads(match.group(1).strip())
        existing = load_orders()
        order_id = f"NG-{1001 + len(existing)}"
        order_record = {
            "order_id": order_id,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "customer_name": str(data.get("customer_name", "Customer")),
            "phone": str(data.get("phone", "")),
            "address": str(data.get("address", "")),
            "items": str(data.get("items", "")),
            "promo_code": str(data.get("promo_code", "NONE")),
            "discount_bdt": str(data.get("discount_bdt", 0)),
            "total_bdt": str(data.get("total_bdt", 0)),
            "payment_method": str(data.get("payment_method", "COD")),
            "trx_id": str(data.get("trx_id", "N/A")),
            "status": "Confirmed",
        }
        save_order(order_record)
        return clean_text, order_record
    except Exception:
        return clean_text, None

cfg = load_settings()
products = load_products()
orders = load_orders()
promos = load_promos()

# --- SIDEBAR ---
with st.sidebar:
    st.markdown(f"### {cfg['store_name']}")
    st.caption(f"Hotline / WhatsApp: {cfg['phone']}")
    st.divider()
    st.markdown("#### Payment Channels")
    st.markdown(f"**bKash:** `{cfg['bkash']}`")
    st.markdown(f"**Nagad:** `{cfg['nagad']}`")
    st.markdown("**COD / 0% EMI:** Available")
    st.divider()

    active_codes = [p["code"] for p in promos if p.get("active")]
    if active_codes:
        st.markdown("#### Active Offers")
        for pr in promos:
            if pr.get("active"):
                off_txt = f"{pr['value']} BDT Off" if pr["type"] == "Flat" else f"{pr['value']}% Off"
                st.markdown(f"Code **`{pr['code']}`** — {off_txt}")
        st.divider()

    with st.expander("Scan QR / Install App", expanded=True):
        app_link = cfg.get("app_url", DEFAULT_APP_URL).strip() or DEFAULT_APP_URL
        qr_bytes = generate_qr_bytes(app_link)
        st.image(qr_bytes, caption="Scan to Open on Phone", use_container_width=True)
        apk_link = cfg.get("apk_url", "").strip()
        if apk_link:
            st.link_button("Download Android APK", apk_link, use_container_width=True)
        st.markdown(
            "**Install App:**\n"
            "- **Android:** Chrome `⋮` → *Add to Home screen*\n"
            "- **iPhone:** Safari `↑` → *Add to Home Screen*\n"
            "- **Mac:** Safari *File* → *Add to Dock...*"
        )

# --- HERO HEADER ---
st.markdown(f"""
<div class="hero">
    <h1>{cfg['store_name'].upper()} — AI COMMERCE SUITE</h1>
    <p>Showroom: {cfg['address']} | Hotline: {cfg['phone']} | Delivery: {cfg['delivery_dhaka']} BDT (Dhaka) / {cfg['delivery_outside']} BDT (Outside) | 0% EMI & Exchange Available</p>
</div>
""", unsafe_allow_html=True)

tab_chat, tab_catalog, tab_admin = st.tabs([
    "AI Sales & EMI Concierge",
    "Visual Product Showroom",
    "Executive Admin Portal"
])

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": f"Assalamu Alaikum! Welcome to **{cfg['store_name']}**. Ask me about smartphone prices, specs, 0% EMI plans, phone exchange, promo codes, or place your order right here!",
        }
    ]
if "quick_prompt" not in st.session_state:
    st.session_state.quick_prompt = None

# ==========================================
# TAB 1: AI SALES & EMI CONCIERGE
# ==========================================
with tab_chat:
    # Quick Action Suggestion Chips
    qc1, qc2, qc3, qc4 = st.columns(4)
    if qc1.button("Latest iPhone Prices", use_container_width=True):
        st.session_state.quick_prompt = "Show me all available iPhone models, specs, and prices."
    if qc2.button("0% EMI Calculator", use_container_width=True):
        st.session_state.quick_prompt = "How does your 0% EMI plan work? Show monthly installments for iPhone 18."
    if qc3.button("Active Promo Codes", use_container_width=True):
        st.session_state.quick_prompt = "What promo codes or discounts are available right now?"
    if qc4.button("Exchange & Showroom", use_container_width=True):
        st.session_state.quick_prompt = "Tell me about your phone exchange policy and showroom address."

    for idx, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("order"):
                ord_data = msg["order"]
                st.markdown(render_html_invoice(ord_data, cfg), unsafe_allow_html=True)
                b_col1, b_col2 = st.columns(2)
                with b_col1:
                    st.link_button(
                        "Confirm & Send via WhatsApp",
                        build_whatsapp_url(ord_data, cfg),
                        use_container_width=True,
                    )
                with b_col2:
                    st.download_button(
                        label="Download Digital Receipt (.html)",
                        data=render_html_invoice(ord_data, cfg),
                        file_name=f"{ord_data['order_id']}_Receipt.html",
                        mime="text/html",
                        key=f"dl_{idx}_{ord_data['order_id']}",
                        use_container_width=True,
                    )

    typed_prompt = st.chat_input("Ask price, EMI, apply promo code, or place order...")
    active_prompt = typed_prompt or st.session_state.quick_prompt
    if st.session_state.quick_prompt:
        st.session_state.quick_prompt = None

    if active_prompt:
        st.session_state.messages.append({"role": "user", "content": active_prompt})
        with st.chat_message("user"):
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
                    for m in st.session_state.messages[-12:]:
                        role = "user" if m["role"] == "user" else "model"
                        contents.append(
                            types.Content(role=role, parts=[types.Part.from_text(text=m["content"])])
                        )

                    sys_prompt = build_system_prompt(load_products(), load_orders(), load_promos(), load_settings())
                    response = client.models.generate_content_stream(
                        model="gemini-2.5-flash",
                        contents=contents,
                        config=types.GenerateContentConfig(
                            system_instruction=sys_prompt,
                            temperature=0.3,
                        ),
                    )
                    for chunk in response:
                        if chunk.text:
                            full_reply += chunk.text
                            preview = re.sub(r"<NEW_ORDER>.*", "", full_reply, flags=re.DOTALL)
                            placeholder.markdown(preview + "▌")

                    clean_reply, new_order = process_order_tag(full_reply)
                    placeholder.markdown(clean_reply)

                    msg_entry = {"role": "assistant", "content": clean_reply}
                    if new_order:
                        msg_entry["order"] = new_order
                        st.success(f"Order Confirmed! Order ID: **{new_order['order_id']}**")
                        st.markdown(render_html_invoice(new_order, cfg), unsafe_allow_html=True)
                        b_col1, b_col2 = st.columns(2)
                        with b_col1:
                            st.link_button(
                                "Confirm & Send via WhatsApp",
                                build_whatsapp_url(new_order, cfg),
                                use_container_width=True,
                            )
                        with b_col2:
                            st.download_button(
                                label="Download Digital Receipt (.html)",
                                data=render_html_invoice(new_order, cfg),
                                file_name=f"{new_order['order_id']}_Receipt.html",
                                mime="text/html",
                                key=f"dl_live_{new_order['order_id']}",
                                use_container_width=True,
                            )

                    st.session_state.messages.append(msg_entry)
                except Exception as e:
                    st.error(f"AI Connection Error: {e}")

# ==========================================
# TAB 2: VISUAL PRODUCT SHOWROOM
# ==========================================
with tab_catalog:
    st.markdown(f"### {cfg['store_name']} — Featured Gadgets & Smartphones")
    search_q = st.text_input("Search model or specs...", placeholder="e.g. iPhone, Samsung, AirPods...")
    filtered = [
        p for p in products
        if search_q.lower() in p["name"].lower() or search_q.lower() in p.get("specs", "").lower()
    ]
    if not filtered:
        st.info("No matching gadgets found.")
    else:
        cols = st.columns(3)
        for idx, item in enumerate(filtered):
            with cols[idx % 3]:
                badge_html = (
                    '<span class="badge-in">In Stock</span>'
                    if item["stock"] == "In Stock"
                    else '<span class="badge-out">Out of Stock</span>'
                )
                img_src = item.get("image_url") or "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=600&q=80"
                st.markdown(f"""
                <div class="prod-card">
                    <img src="{img_src}" style="width:100%; height:180px; object-fit:cover; border-radius:10px;"/>
                    <h4>{item['name']}</h4>
                    <div>{badge_html}</div>
                    <div class="prod-price">BDT {item['price']:,}</div>
                    <div class="prod-specs">{item.get('specs', '')}</div>
                </div>
                """, unsafe_allow_html=True)
                if item["stock"] == "In Stock":
                    if st.button(f"Order {item['name']}", key=f"ord_btn_{idx}", use_container_width=True):
                        st.session_state.quick_prompt = f"I want to order {item['name']} (Price: {item['price']:,} BDT)."
                        st.info("Switched prompt! Click the **AI Sales & EMI Concierge** tab to complete your order.")

# ==========================================
# TAB 3: EXECUTIVE ADMIN PORTAL
# ==========================================
with tab_admin:
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:
        _, col_mid, _ = st.columns([1, 1.4, 1])
        with col_mid:
            st.markdown("""
            <div class="login-box">
                <h3 style="color:#a5b4fc; margin-bottom:6px;">Executive Admin Access</h3>
                <p style="color:#94a3b8; font-size:13px;">Sign in to manage orders, inventory, promo codes, analytics & QR</p>
            </div>
            """, unsafe_allow_html=True)
            with st.form("admin_login_form"):
                pwd = st.text_input("Admin Password", type="password", placeholder="Enter admin password")
                submitted = st.form_submit_button("Unlock Portal", use_container_width=True)
                if submitted:
                    expected_pwd = st.secrets.get("ADMIN_PASSWORD", "admin123")
                    if pwd == expected_pwd:
                        st.session_state.admin_logged_in = True
                        st.rerun()
                    else:
                        st.error("Incorrect password.")
    else:
        top_l, top_r = st.columns([5, 1])
        with top_l:
            st.markdown(f"### {cfg['store_name']} — Executive Control Center")
        with top_r:
            if st.button("Logout", use_container_width=True):
                st.session_state.admin_logged_in = False
                st.rerun()

        orders = load_orders()
        products = load_products()
        promos = load_promos()

        confirmed_rev = sum(
            int(float(o.get("total_bdt", 0)))
            for o in orders
            if o.get("status") != "Cancelled"
        )
        total_disc = sum(
            int(float(o.get("discount_bdt", 0)))
            for o in orders
            if o.get("status") != "Cancelled"
        )
        pending_count = sum(1 for o in orders if o.get("status") in ["Confirmed", "Processing"])
        in_stock_count = sum(1 for p in products if p["stock"] == "In Stock")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Orders", len(orders))
        m2.metric("Net Revenue", f"BDT {confirmed_rev:,}")
        m3.metric("Pending Fulfillment", pending_count)
        m4.metric("Active Catalog", f"{in_stock_count}/{len(products)}")

        st.divider()
        sub_orders, sub_inv, sub_promos, sub_analytics, sub_qr, sub_settings = st.tabs([
            "Orders & Fulfillment",
            "Inventory & Photos",
            "Promo Codes",
            "Sales Analytics",
            "QR Code Generator",
            "Store & EMI Settings"
        ])

        # --- SUB-TAB 1: ORDERS & FULFILLMENT ---
        with sub_orders:
            if not orders:
                st.info("No customer orders recorded yet.")
            else:
                st.dataframe(list(reversed(orders)), use_container_width=True)
                st.markdown("#### Update Order Status & Print Receipt")
                order_ids = [o["order_id"] for o in reversed(orders)]
                c1, c2, c3 = st.columns([2, 2, 1])
                with c1:
                    sel_id = st.selectbox("Select Order ID", order_ids)
                selected_order = next((o for o in orders if o["order_id"] == sel_id), None)
                statuses = ["Confirmed", "Processing", "Shipped", "Delivered", "Cancelled"]
                cur_idx = statuses.index(selected_order["status"]) if selected_order and selected_order["status"] in statuses else 0
                with c2:
                    new_status = st.selectbox("New Status", statuses, index=cur_idx)
                with c3:
                    st.write("")
                    st.write("")
                    if st.button("Update Status", use_container_width=True):
                        for o in orders:
                            if o["order_id"] == sel_id:
                                o["status"] = new_status
                        save_all_orders(orders)
                        st.success(f"Updated {sel_id} to {new_status}")
                        st.rerun()

                if selected_order:
                    st.download_button(
                        label=f"Download {sel_id} Branded Receipt (.html)",
                        data=render_html_invoice(selected_order, cfg),
                        file_name=f"{sel_id}_Receipt.html",
                        mime="text/html",
                    )

        # --- SUB-TAB 2: INVENTORY & PHOTOS ---
        with sub_inv:
            st.markdown("#### Add New Gadget to Showroom")
            with st.form("add_prod_form", clear_on_submit=True):
                ac1, ac2, ac3 = st.columns([3, 1.5, 1.5])
                with ac1:
                    n_name = st.text_input("Model Name", placeholder="e.g. Pixel 10 Pro (256GB)")
                with ac2:
                    n_price = st.number_input("Price (BDT)", min_value=100, step=500, value=65000)
                with ac3:
                    n_stock = st.selectbox("Availability", ["In Stock", "Out of Stock"])
                ac4, ac5 = st.columns([2, 2])
                with ac4:
                    n_specs = st.text_input("Key Specs & Warranty", placeholder="Tensor G5 | 16GB RAM | 1 Yr Warranty")
                with ac5:
                    n_img = st.text_input("Product Photo URL (Optional)", placeholder="https://...")
                if st.form_submit_button("Add Product", use_container_width=True) and n_name.strip():
                    products.append({
                        "name": n_name.strip(),
                        "price": int(n_price),
                        "stock": n_stock,
                        "specs": n_specs.strip() or "Official Warranty",
                        "image_url": n_img.strip() or "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=600&q=80",
                    })
                    save_products(products)
                    st.success(f"Added {n_name.strip()}!")
                    st.rerun()

            st.markdown("#### Edit Existing Products")
            for idx, item in enumerate(products):
                with st.expander(f"{item['name']} — BDT {item['price']:,} ({item['stock']})"):
                    ec1, ec2, ec3 = st.columns([3, 1.5, 1.5])
                    u_name = ec1.text_input("Name", value=item["name"], key=f"pn_{idx}")
                    u_price = ec2.number_input("Price", value=int(item["price"]), step=500, key=f"pp_{idx}")
                    u_stock = ec3.selectbox("Stock", ["In Stock", "Out of Stock"], index=0 if item["stock"] == "In Stock" else 1, key=f"ps_{idx}")
                    u_specs = st.text_input("Specs", value=item.get("specs", ""), key=f"psp_{idx}")
                    u_img = st.text_input("Image URL", value=item.get("image_url", ""), key=f"pi_{idx}")
                    b1, b2 = st.columns(2)
                    if b1.button("Save Changes", key=f"save_{idx}", use_container_width=True):
                        products[idx] = {
                            "name": u_name.strip(),
                            "price": int(u_price),
                            "stock": u_stock,
                            "specs": u_specs.strip(),
                            "image_url": u_img.strip(),
                        }
                        save_products(products)
                        st.toast("Saved!")
                        st.rerun()
                    if b2.button("Delete Item", key=f"del_{idx}", use_container_width=True):
                        products.pop(idx)
                        save_products(products)
                        st.rerun()

        # --- SUB-TAB 3: PROMO CODES ---
        with sub_promos:
            st.markdown("#### Create New Discount / Promo Code")
            with st.form("add_promo_form", clear_on_submit=True):
                pc1, pc2, pc3, pc4 = st.columns([2, 1.5, 1.5, 1.2])
                p_code = pc1.text_input("Promo Code", placeholder="e.g. EID1000").upper().strip()
                p_type = pc2.selectbox("Discount Type", ["Flat", "Percent"])
                p_val = pc3.number_input("Value (BDT or %)", min_value=1, value=500)
                pc4.write("")
                pc4.write("")
                if pc4.form_submit_button("Create", use_container_width=True) and p_code:
                    promos.append({"code": p_code, "type": p_type, "value": int(p_val), "active": True})
                    save_promos(promos)
                    st.success(f"Promo {p_code} created!")
                    st.rerun()

            st.markdown("#### Manage Promo Codes")
            for idx, pr in enumerate(promos):
                c1, c2, c3, c4 = st.columns([2, 2, 1.5, 1.5])
                c1.markdown(f"**`{pr['code']}`**")
                c2.write(f"{pr['value']} {'BDT Flat' if pr['type'] == 'Flat' else '% Off'}")
                is_act = c3.checkbox("Active", value=pr.get("active", True), key=f"pr_act_{idx}")
                if is_act != pr.get("active", True):
                    promos[idx]["active"] = is_act
                    save_promos(promos)
                    st.rerun()
                if c4.button("Delete", key=f"pr_del_{idx}"):
                    promos.pop(idx)
                    save_promos(promos)
                    st.rerun()

        # --- SUB-TAB 4: SALES ANALYTICS ---
        with sub_analytics:
            st.markdown("#### Revenue & Order Insights")
            ac1, ac2 = st.columns(2)
            ac1.metric("Total Discounts Given", f"BDT {total_disc:,}")
            delivered_count = sum(1 for o in orders if o.get("status") == "Delivered")
            ac2.metric("Completed Deliveries", delivered_count)

            if orders:
                rev_by_method = {}
                for o in orders:
                    if o.get("status") != "Cancelled":
                        pm = o.get("payment_method", "COD")
                        rev_by_method[pm] = rev_by_method.get(pm, 0) + int(float(o.get("total_bdt", 0)))
                if rev_by_method:
                    st.markdown("##### Revenue by Payment Channel (BDT)")
                    st.bar_chart(rev_by_method)

                if os.path.exists(ORDERS_FILE):
                    with open(ORDERS_FILE, "rb") as f:
                        st.download_button(
                            label="Export Full Orders Report (CSV / Excel)",
                            data=f.read(),
                            file_name="NexGen_Gadgets_Sales_Report.csv",
                            mime="text/csv",
                        )
            else:
                st.info("Charts and CSV export will populate automatically once orders arrive.")

        # --- SUB-TAB 5: QR CODE GENERATOR ---
        with sub_qr:
            st.markdown("#### Printable Showroom & Packaging QR Code")
            ql, qr_col = st.columns([2, 1.2])
            with ql:
                qr_target_url = st.text_input(
                    "QR Code Destination Link",
                    value=cfg.get("app_url", DEFAULT_APP_URL),
                )
                if st.button("Save Default QR Link"):
                    cfg["app_url"] = qr_target_url.strip() or DEFAULT_APP_URL
                    save_settings(cfg)
                    st.success("Default QR link updated!")
                    st.rerun()
            with qr_col:
                qr_png = generate_qr_bytes(qr_target_url.strip() or DEFAULT_APP_URL)
                st.image(qr_png, caption=f"{cfg['store_name']} QR Code", width=230)
                st.download_button(
                    label="Download Printable QR (PNG)",
                    data=qr_png,
                    file_name="NexGen_Gadgets_QR.png",
                    mime="image/png",
                    use_container_width=True,
                )

        # --- SUB-TAB 6: STORE & EMI SETTINGS ---
        with sub_settings:
            st.markdown("#### Store Profile, EMI Banks, Exchange Policy & Payments")
            with st.form("settings_form"):
                sc1, sc2 = st.columns(2)
                with sc1:
                    s_name = st.text_input("Store Name", value=cfg["store_name"])
                    s_phone = st.text_input("Hotline Number", value=cfg["phone"])
                    s_bkash = st.text_input("bKash Number", value=cfg["bkash"])
                    s_dhaka = st.number_input("Inside Dhaka Delivery (BDT)", value=int(cfg["delivery_dhaka"]), step=10)
                with sc2:
                    s_addr = st.text_input("Showroom Address", value=cfg["address"])
                    s_nagad = st.text_input("Nagad Number", value=cfg["nagad"])
                    s_outside = st.number_input("Outside Dhaka Delivery (BDT)", value=int(cfg["delivery_outside"]), step=10)
                    s_wa = st.text_input("WhatsApp Number (with 88)", value=cfg.get("whatsapp", "8801411734985"))

                s_emi = st.text_input("EMI Banks & Terms", value=cfg.get("emi_banks", ""))
                s_exch = st.text_input("Phone Exchange Policy", value=cfg.get("exchange_policy", ""))
                s_apk = st.text_input("Android APK Link (Optional)", value=cfg.get("apk_url", ""))

                if st.form_submit_button("Save All Settings", use_container_width=True):
                    cfg.update({
                        "store_name": s_name.strip(),
                        "address": s_addr.strip(),
                        "phone": s_phone.strip(),
                        "whatsapp": s_wa.strip(),
                        "bkash": s_bkash.strip(),
                        "nagad": s_nagad.strip(),
                        "delivery_dhaka": int(s_dhaka),
                        "delivery_outside": int(s_outside),
                        "emi_banks": s_emi.strip(),
                        "exchange_policy": s_exch.strip(),
                        "apk_url": s_apk.strip(),
                    })
                    save_settings(cfg)
                    st.success("All settings updated for NexGen Gadgets!")
                    st.rerun()
