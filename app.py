import os
import re
import csv
import io
import json
import time
from datetime import datetime
import streamlit as st
import qrcode
from google import genai
from google.genai import types

st.set_page_config(page_title="TechBazar BD | AI Commerce", layout="wide")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #0b0f19 0%, #111827 100%); color: #f8fafc; }
.hero { background: linear-gradient(90deg, #1e1b4b, #0f172a); border: 1px solid #4f46e5; border-radius: 14px; padding: 18px 24px; margin-bottom: 18px; }
.hero h1 { margin: 0; font-size: 26px; color: #818cf8; }
.hero p { margin: 4px 0 0; font-size: 13px; color: #94a3b8; }
div[data-testid="stMetric"] { background: #1e293b; border: 1px solid #334155; border-top: 3px solid #6366f1; padding: 14px; border-radius: 10px; }
.login-box { background: #1e293b; border: 1px solid #4f46e5; border-radius: 16px; padding: 28px; text-align: center; margin-top: 20px; }
</style>
""", unsafe_allow_html=True)

PRODUCTS_FILE = "products.csv"
ORDERS_FILE = "orders.csv"
SETTINGS_FILE = "store_settings.json"
DEFAULT_APP_URL = "https://techbazar-ai-bot-8wpxyga9ggtwjdccat2kmb.streamlit.app"

DEFAULT_PRODUCTS = [
    {"name": "iPhone 18 (128GB)", "price": 135000, "stock": "In Stock"},
    {"name": "iPhone 18 Pro Max (256GB)", "price": 175000, "stock": "In Stock"},
    {"name": "Samsung Galaxy S26 Ultra", "price": 155000, "stock": "In Stock"},
    {"name": "Apple AirPods Pro 3", "price": 28500, "stock": "In Stock"},
    {"name": "Nothing Watch Pro 2", "price": 6800, "stock": "Out of Stock"},
]

DEFAULT_SETTINGS = {
    "store_name": "TechBazar BD",
    "address": "House 12, Road 5, Dhanmondi, Dhaka",
    "phone": "+880 1411734985",
    "bkash": "01326365431",
    "nagad": "01326365431 (Personal)",
    "delivery_dhaka": 60,
    "delivery_outside": 120,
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
                })
            except Exception:
                continue
    return items

def save_products(items):
    with open(PRODUCTS_FILE, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "price", "stock"])
        writer.writeheader()
        writer.writerows(items)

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
        "items", "total_bdt", "payment_method", "trx_id", "status"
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

def format_invoice(order, cfg):
    return (
        f"========================================\n"
        f"          {cfg['store_name'].upper()} - INVOICE\n"
        f"========================================\n"
        f"Order ID   : {order['order_id']}\n"
        f"Date       : {order['timestamp']}\n"
        f"Status     : {order['status']}\n"
        f"----------------------------------------\n"
        f"Customer   : {order['customer_name']}\n"
        f"Phone      : {order['phone']}\n"
        f"Address    : {order['address']}\n"
        f"----------------------------------------\n"
        f"Items      : {order['items']}\n"
        f"Total      : BDT {order['total_bdt']}\n"
        f"Payment    : {order['payment_method']}\n"
        f"TrxID      : {order['trx_id']}\n"
        f"========================================\n"
        f"Helpline: {cfg['phone']} | Thank you!"
    )

def build_system_prompt(products, orders, cfg):
    catalog_lines = "\n".join(
        [f"- {p['name']} | Price: {p['price']:,} BDT | Status: {p['stock']}" for p in products]
    )
    order_lines = "\n".join(
        [
            f"- {o['order_id']} | Customer: {o['customer_name']} | Phone: {o['phone']} | "
            f"Items: {o['items']} | Total: {o['total_bdt']} BDT | Payment: {o['payment_method']} | Status: {o['status']}"
            for o in orders[-40:]
        ]
    ) or "No orders yet."

    return f"""
You are the official AI Sales & Order Assistant for **{cfg['store_name']}** in Bangladesh.
Respond clearly, politely, and naturally in the exact language the customer uses (English, Bengali, or Banglish).

### STORE INFORMATION
- Showroom: {cfg['address']}
- Hotline / WhatsApp: {cfg['phone']}
- Delivery Charge: Inside Dhaka {cfg['delivery_dhaka']} BDT | Outside Dhaka {cfg['delivery_outside']} BDT
- Payment Methods: Cash on Delivery (COD), bKash ({cfg['bkash']}), Nagad ({cfg['nagad']}), Card at Showroom

### LIVE PRODUCT CATALOG
{catalog_lines}

### RECENT ORDERS (FOR ORDER TRACKING)
{order_lines}

### ORDER TAKING & TRACKING RULES
1. **Product & Price Inquiries**: Answer accurately using ONLY the Live Product Catalog above. Never invent unverified models or prices.
2. **Order Tracking**: If a user asks about an order ID (like TB-1042) or provides their phone number, check the Recent Orders list and share the exact status, items, and total amount.
3. **Placing an Order**: Collect these 4 required details before confirming:
   - Product name & quantity
   - Customer's full name
   - Active Bangladeshi mobile number (01XXXXXXXXX)
   - Full delivery address (and whether Inside or Outside Dhaka)
   - Preferred payment method (COD, bKash, or Nagad) — if bKash/Nagad, ask for Transaction ID (TrxID) or mark as "Pending Payment" if they wish to pay later.
4. **Order Confirmation Output**: Once you have all required details and confirm the order, output this exact hidden tag at the VERY END of your response (do not explain the tag to the user):
   <NEW_ORDER>{{"customer_name": "...", "phone": "...", "address": "...", "items": "...", "total_bdt": 135060, "payment_method": "COD", "trx_id": "N/A"}}</NEW_ORDER>
   (Calculate `total_bdt` accurately = product price(s) + delivery charge).
"""

def process_order_tag(reply_text):
    match = re.search(r"<NEW_ORDER>(.*?)</NEW_ORDER>", reply_text, re.DOTALL)
    clean_text = re.sub(r"<NEW_ORDER>.*?</NEW_ORDER>", "", reply_text, flags=re.DOTALL).strip()
    if not match:
        return clean_text, None
    try:
        data = json.loads(match.group(1).strip())
        existing = load_orders()
        order_id = f"TB-{1001 + len(existing)}"
        order_record = {
            "order_id": order_id,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "customer_name": str(data.get("customer_name", "Customer")),
            "phone": str(data.get("phone", "")),
            "address": str(data.get("address", "")),
            "items": str(data.get("items", "")),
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

# --- SIDEBAR ---
with st.sidebar:
    st.markdown(f"### {cfg['store_name']}")
    st.caption(f"Hotline: {cfg['phone']}")
    st.divider()
    st.markdown("#### Payment Channels")
    st.markdown(f"**bKash:** `{cfg['bkash']}`")
    st.markdown(f"**Nagad:** `{cfg['nagad']}`")
    st.markdown("**COD / Card:** Available")
    st.divider()
    st.markdown("#### Live Catalog")
    for p in products:
        badge = "In Stock" if p["stock"] == "In Stock" else "Out of Stock"
        st.markdown(f"**{p['name']}** — BDT {p['price']:,} `[{badge}]`")
    st.divider()

    with st.expander("Scan QR / Install App"):
        app_link = cfg.get("app_url", DEFAULT_APP_URL).strip() or DEFAULT_APP_URL
        qr_bytes = generate_qr_bytes(app_link)
        st.image(qr_bytes, caption="Scan with Phone Camera", use_container_width=True)
        apk_link = cfg.get("apk_url", "").strip()
        if apk_link:
            st.link_button("Download Android APK", apk_link, use_container_width=True)
        st.markdown(
            "**Install on Phone / PC:**\n"
            "- **Android (Chrome):** Menu `⋮` → *Add to Home screen*\n"
            "- **iPhone (Safari):** Share `↑` → *Add to Home Screen*\n"
            "- **Mac (Safari):** *File* → *Add to Dock...*\n"
            "- **Windows (Chrome/Edge):** Address bar *Install* icon"
        )

# --- HERO HEADER ---
st.markdown(f"""
<div class="hero">
    <h1>{cfg['store_name'].upper()} — AI COMMERCE SUITE</h1>
    <p>Showroom: {cfg['address']} | Hotline: {cfg['phone']} | Delivery: {cfg['delivery_dhaka']} BDT (Dhaka) / {cfg['delivery_outside']} BDT (Outside) | COD, bKash, Nagad & Card</p>
</div>
""", unsafe_allow_html=True)

tab_chat, tab_admin = st.tabs(["Customer AI Concierge", "Executive Admin Portal"])

# ==========================================
# TAB 1: CUSTOMER AI CONCIERGE
# ==========================================
with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": f"Assalamu Alaikum! Welcome to **{cfg['store_name']}**. Ask me about product prices, stock availability, place an order, or share your Order ID (e.g., `TB-1001`) to track your delivery.",
            }
        ]

    for idx, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("order"):
                ord_data = msg["order"]
                with st.expander(f"Digital Receipt — {ord_data['order_id']}", expanded=True):
                    st.code(format_invoice(ord_data, cfg), language="text")
                    st.download_button(
                        label="Download Invoice (.txt)",
                        data=format_invoice(ord_data, cfg),
                        file_name=f"{ord_data['order_id']}_Invoice.txt",
                        mime="text/plain",
                        key=f"dl_{idx}_{ord_data['order_id']}",
                    )

    if prompt := st.chat_input("Ask price, place order, or track by Order ID..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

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

                    sys_prompt = build_system_prompt(load_products(), load_orders(), load_settings())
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
                        st.success(f"Order Confirmed! Your Order ID is **{new_order['order_id']}**.")
                        with st.expander(f"Digital Receipt — {new_order['order_id']}", expanded=True):
                            st.code(format_invoice(new_order, cfg), language="text")
                            st.download_button(
                                label="Download Invoice (.txt)",
                                data=format_invoice(new_order, cfg),
                                file_name=f"{new_order['order_id']}_Invoice.txt",
                                mime="text/plain",
                                key=f"dl_live_{new_order['order_id']}",
                            )

                    st.session_state.messages.append(msg_entry)
                except Exception as e:
                    st.error(f"AI Connection Error: {e}")

# ==========================================
# TAB 2: EXECUTIVE ADMIN PORTAL
# ==========================================
with tab_admin:
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:
        _, col_mid, _ = st.columns([1, 1.4, 1])
        with col_mid:
            st.markdown("""
            <div class="login-box">
                <h3 style="color:#818cf8; margin-bottom:6px;">Executive Admin Access</h3>
                <p style="color:#94a3b8; font-size:13px;">Sign in to manage orders, inventory, QR code & store settings</p>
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
            st.markdown(f"### {cfg['store_name']} — Management Dashboard")
        with top_r:
            if st.button("Logout", use_container_width=True):
                st.session_state.admin_logged_in = False
                st.rerun()

        orders = load_orders()
        products = load_products()

        confirmed_rev = sum(
            int(float(o.get("total_bdt", 0)))
            for o in orders
            if o.get("status") != "Cancelled"
        )
        pending_count = sum(1 for o in orders if o.get("status") in ["Confirmed", "Processing"])
        in_stock_count = sum(1 for p in products if p["stock"] == "In Stock")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Orders", len(orders))
        m2.metric("Active Revenue", f"BDT {confirmed_rev:,}")
        m3.metric("Pending Fulfillment", pending_count)
        m4.metric("Models In Stock", f"{in_stock_count}/{len(products)}")

        st.divider()
        sub_orders, sub_inv, sub_qr, sub_settings = st.tabs([
            "Orders & Fulfillment",
            "Inventory & Pricing",
            "QR Code Generator",
            "Store & Payment Settings"
        ])

        # --- SUB-TAB 1: ORDERS & FULFILLMENT ---
        with sub_orders:
            if not orders:
                st.info("No customer orders recorded yet.")
            else:
                st.dataframe(list(reversed(orders)), use_container_width=True)
                st.markdown("#### Update Order Status & Print Invoice")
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
                        label=f"Download {sel_id} Customer Invoice",
                        data=format_invoice(selected_order, cfg),
                        file_name=f"{sel_id}_Invoice.txt",
                        mime="text/plain",
                    )

        # --- SUB-TAB 2: INVENTORY & PRICING ---
        with sub_inv:
            st.markdown("#### Add New Product")
            with st.form("add_prod_form", clear_on_submit=True):
                ac1, ac2, ac3, ac4 = st.columns([3, 2, 2, 1.5])
                with ac1:
                    n_name = st.text_input("Model Name", placeholder="e.g. Pixel 10 Pro (256GB)")
                with ac2:
                    n_price = st.number_input("Price (BDT)", min_value=100, step=500, value=50000)
                with ac3:
                    n_stock = st.selectbox("Availability", ["In Stock", "Out of Stock"])
                with ac4:
                    st.write("")
                    st.write("")
                    add_btn = st.form_submit_button("Add Item", use_container_width=True)
                if add_btn and n_name.strip():
                    products.append({"name": n_name.strip(), "price": int(n_price), "stock": n_stock})
                    save_products(products)
                    st.success(f"Added {n_name.strip()}!")
                    st.rerun()

            st.markdown("#### Edit Existing Catalog")
            for idx, item in enumerate(products):
                ec1, ec2, ec3, ec4 = st.columns([3, 2, 2, 1.5])
                with ec1:
                    u_name = st.text_input("Name", value=item["name"], key=f"pn_{idx}", label_visibility="collapsed")
                with ec2:
                    u_price = st.number_input("Price", value=int(item["price"]), step=500, key=f"pp_{idx}", label_visibility="collapsed")
                with ec3:
                    u_stock = st.selectbox(
                        "Stock",
                        ["In Stock", "Out of Stock"],
                        index=0 if item["stock"] == "In Stock" else 1,
                        key=f"ps_{idx}",
                        label_visibility="collapsed",
                    )
                with ec4:
                    b1, b2 = st.columns(2)
                    with b1:
                        if st.button("Save", key=f"save_{idx}"):
                            products[idx] = {"name": u_name.strip(), "price": int(u_price), "stock": u_stock}
                            save_products(products)
                            st.toast("Saved!")
                            st.rerun()
                    with b2:
                        if st.button("Del", key=f"del_{idx}"):
                            products.pop(idx)
                            save_products(products)
                            st.rerun()

        # --- SUB-TAB 3: QR CODE GENERATOR ---
        with sub_qr:
            st.markdown("#### Printable Store QR Code (For Showroom, Banner & Packaging)")
            ql, qr_col = st.columns([2, 1.2])
            with ql:
                qr_target_url = st.text_input(
                    "QR Code Destination Link (Your App URL)",
                    value=cfg.get("app_url", DEFAULT_APP_URL),
                )
                st.info(
                    "**How to use this QR Code:**\n"
                    "1. Click **Download Printable QR Code (PNG)** on the right.\n"
                    "2. Print it on a sticker or standee for your Dhanmondi showroom desk.\n"
                    "3. Add it to your Facebook posts, visiting cards, and delivery boxes so customers can scan and order instantly."
                )
                if st.button("Save Default QR Link"):
                    cfg["app_url"] = qr_target_url.strip() or DEFAULT_APP_URL
                    save_settings(cfg)
                    st.success("Default QR link updated!")
                    st.rerun()
            with qr_col:
                final_qr_url = qr_target_url.strip() or DEFAULT_APP_URL
                qr_png = generate_qr_bytes(final_qr_url)
                st.image(qr_png, caption=f"{cfg['store_name']} QR Code", width=240)
                st.download_button(
                    label="Download Printable QR Code (PNG)",
                    data=qr_png,
                    file_name="TechBazar_BD_QR_Code.png",
                    mime="image/png",
                    use_container_width=True,
                )

        # --- SUB-TAB 4: STORE & PAYMENT SETTINGS ---
        with sub_settings:
            st.markdown("#### Update Store Profile, Payment Numbers, Delivery Charges & App Link")
            with st.form("settings_form"):
                sc1, sc2 = st.columns(2)
                with sc1:
                    s_name = st.text_input("Store Name (Appears on Invoices)", value=cfg["store_name"])
                    s_phone = st.text_input("Store Hotline Number", value=cfg["phone"])
                    s_bkash = st.text_input("bKash Merchant / Personal Number", value=cfg["bkash"])
                    s_dhaka = st.number_input("Inside Dhaka Delivery Charge (BDT)", value=int(cfg["delivery_dhaka"]), step=10)
                with sc2:
                    s_addr = st.text_input("Showroom Address", value=cfg["address"])
                    s_nagad = st.text_input("Nagad Merchant / Personal Number", value=cfg["nagad"])
                    s_outside = st.number_input("Outside Dhaka Delivery Charge (BDT)", value=int(cfg["delivery_outside"]), step=10)
                    s_app_url = st.text_input("Live App Web Link (For QR Code)", value=cfg.get("app_url", DEFAULT_APP_URL))

                s_apk = st.text_input(
                    "Android APK / Direct App Download URL (Optional - Google Drive Link)",
                    value=cfg.get("apk_url", ""),
                    placeholder="https://drive.google.com/...",
                )

                if st.form_submit_button("Save Store & Payment Settings", use_container_width=True):
                    cfg.update({
                        "store_name": s_name.strip(),
                        "address": s_addr.strip(),
                        "phone": s_phone.strip(),
                        "bkash": s_bkash.strip(),
                        "nagad": s_nagad.strip(),
                        "delivery_dhaka": int(s_dhaka),
                        "delivery_outside": int(s_outside),
                        "app_url": s_app_url.strip() or DEFAULT_APP_URL,
                        "apk_url": s_apk.strip(),
                    })
                    save_settings(cfg)
                    st.success("Store settings & QR link updated!")
                    st.rerun()
