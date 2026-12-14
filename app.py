import os
import re
import csv
import time
from datetime import datetime
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="TechBazar BD | AI Commerce", layout="wide")

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #0b0f19 0%, #111827 100%); color: #f8fafc; }
.hero { background: linear-gradient(90deg, #1e1b4b, #0f172a); border: 1px solid #4f46e5; border-radius: 14px; padding: 18px 24px; margin-bottom: 18px; }
.hero h1 { margin: 0; font-size: 26px; color: #818cf8; }
.hero p { margin: 4px 0 0; color: #94a3b8; font-size: 13px; }
div[data-testid="stMetric"] { background: #1e293b; border: 1px solid #334155; border-top: 3px solid #6366f1; padding: 14px; border-radius: 12px; }
.login-box { background: #1e293b; border: 1px solid #4f46e5; border-radius: 16px; padding: 28px; text-align: center; margin-top: 15px; }
</style>
""", unsafe_allow_html=True)

try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    API_KEY = "YOUR_API_KEY"

client = genai.Client(api_key=API_KEY)

ORDER_FILE = "orders.csv"
PRODUCT_FILE = "products.csv"
ADMIN_PASSWORD = "admin123"


def init_products():
    if not os.path.isfile(PRODUCT_FILE):
        items = [
            ["iPhone 18 (128GB)", "135000", "In Stock"],
            ["iPhone 18 Pro Max (256GB)", "175000", "In Stock"],
            ["Samsung Galaxy S26 Ultra", "155000", "In Stock"],
            ["Apple AirPods Pro 3", "28500", "In Stock"],
            ["Nothing Watch Pro 2", "6800", "Out of Stock"],
        ]
        with open(PRODUCT_FILE, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Product", "Price", "Status"])
            w.writerows(items)


def load_products():
    init_products()
    with open(PRODUCT_FILE, "r", encoding="utf-8") as f:
        return list(csv.reader(f))[1:]


def save_products(products):
    with open(PRODUCT_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Product", "Price", "Status"])
        w.writerows(products)


def load_orders():
    if not os.path.isfile(ORDER_FILE):
        return []
    with open(ORDER_FILE, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))[1:]
    data = []
    for r in rows:
        if len(r) >= 7:
            tot = int(r[7]) if len(r) > 7 and str(r[7]).isdigit() else 0
            pay = r[8] if len(r) > 8 and r[8] else "Cash on Delivery"
            stt = r[9] if len(r) > 9 and r[9] else "Processing"
            data.append([r[0], r[1], r[2], r[3], r[4], r[5], r[6], tot, pay, stt])
    return data


def save_all_orders(orders):
    with open(ORDER_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Order ID", "Time", "Customer Name", "Phone", "Address", "Product", "Quantity", "Total BDT", "Payment", "Status"])
        w.writerows(orders)


def build_invoice(oid, otime, cname, phone, addr, zone, pname, qty, uprice, sub, deliv, tot, pay_method):
    is_cod = "cod" in pay_method.lower() or "cash" in pay_method.lower()
    stamp_text = "PAYABLE ON DELIVERY" if is_cod else f"PAID VIA {pay_method.upper()}"
    stamp_color = "#d32f2f" if is_cod else "#1b5e20"

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Invoice {oid}</title>
<style>
body {{ font-family: Arial, sans-serif; background: #f4f6f9; padding: 30px; color: #222; }}
.box {{ max-width: 700px; margin: auto; background: #fff; padding: 30px; border-radius: 10px; border-top: 6px solid #4f46e5; }}
.top {{ display: flex; justify-content: space-between; border-bottom: 2px solid #eee; padding-bottom: 15px; }}
.brand h1 {{ margin: 0; color: #4f46e5; font-size: 24px; }}
.meta {{ text-align: right; }}
.badge {{ background: #e8f5e9; color: #1b5e20; padding: 4px 10px; font-weight: bold; font-size: 12px; border-radius: 4px; }}
.grid {{ display: flex; gap: 15px; margin: 20px 0; }}
.card {{ flex: 1; background: #f9fafc; padding: 12px; border-radius: 6px; border: 1px solid #e5e9f0; font-size: 14px; }}
table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
th {{ background: #4f46e5; color: #fff; text-align: left; padding: 10px; font-size: 13px; }}
td {{ padding: 10px; border-bottom: 1px solid #eee; font-size: 14px; }}
.r {{ text-align: right; }}
.tot {{ width: 280px; margin-left: auto; margin-top: 15px; }}
.tot td {{ border: none; padding: 6px 10px; }}
.grand {{ background: #eef2ff; font-weight: bold; color: #4f46e5; font-size: 16px; }}
.stamp {{ border: 2px dashed {stamp_color}; color: {stamp_color}; padding: 6px 12px; font-weight: bold; display: inline-block; margin-top: 15px; }}
.foot {{ margin-top: 30px; border-top: 1px solid #eee; padding-top: 12px; font-size: 12px; color: #666; text-align: center; }}
.btn {{ display: block; width: 180px; margin: 20px auto 0; padding: 10px; background: #4f46e5; color: #fff; border: none; border-radius: 6px; cursor: pointer; }}
@media print {{ .btn {{ display: none; }} }}
</style>
</head>
<body>
<div class="box">
  <div class="top">
    <div class="brand">
      <h1>TECHBAZAR BD</h1>
      <p>House 12, Road 5, Dhanmondi, Dhaka<br>Hotline: +880 1700-000000</p>
    </div>
    <div class="meta">
      <h3>OFFICIAL INVOICE</h3>
      <p>No: <strong>{oid}</strong><br>Date: {otime}</p>
      <span class="badge">CONFIRMED</span>
    </div>
  </div>
  <div class="grid">
    <div class="card">
      <strong>BILLED TO:</strong><br>{cname}<br>Phone: {phone}<br>Address: {addr}
    </div>
    <div class="card">
      <strong>DELIVERY INFO:</strong><br>Zone: {zone}<br>Payment: {pay_method}<br>Ref: {oid}-BD
    </div>
  </div>
  <table>
    <tr>
      <th>SL</th><th>Product</th><th class="r">Price</th><th class="r">Qty</th><th class="r">Total</th>
    </tr>
    <tr>
      <td>01</td><td><strong>{pname}</strong></td><td class="r">BDT {uprice:,}</td><td class="r">{qty}</td><td class="r">BDT {sub:,}</td>
    </tr>
  </table>
  <div style="display:flex; justify-content:space-between;">
    <div><div class="stamp">{stamp_text}</div></div>
    <table class="tot">
      <tr><td>Subtotal:</td><td class="r">BDT {sub:,}</td></tr>
      <tr><td>Delivery:</td><td class="r">BDT {deliv:,}</td></tr>
      <tr class="grand"><td>Grand Total:</td><td class="r">BDT {tot:,}</td></tr>
    </table>
  </div>
  <div class="foot">7-Day Easy Return Policy Applicable. Computer-generated invoice.</div>
  <button class="btn" onclick="window.print()">Print / Save PDF</button>
</div>
</body>
</html>"""


def re_invoice(order_row):
    oid, otime, cname, phone, addr, pname, qty, tot, pay_method, _ = order_row
    qty_int = int(qty) if str(qty).isdigit() else 1
    is_dhaka = "dhaka" in addr.lower() or "ঢাকা" in addr
    deliv = 60 if is_dhaka else 120
    zone = "Inside Dhaka (24 Hrs)" if is_dhaka else "Outside Dhaka (3-4 Days)"
    sub = max(int(tot) - deliv, 0)
    uprice = int(sub / qty_int) if qty_int > 0 else sub
    return build_invoice(oid, otime, cname, phone, addr, zone, pname, qty_int, uprice, sub, deliv, int(tot), pay_method)


def save_order_to_csv(c_name, phone, address, p_name, qty="1", pay_method="Cash on Delivery"):
    products = load_products()
    unit_price = 0
    for p in products:
        if p[0].lower() in p_name.lower() or p_name.lower() in p[0].lower():
            unit_price = int(p[1])
            break
    digits = re.sub(r"\D", "", str(qty)) or "1"
    qty_int = int(digits)
    is_dhaka = "dhaka" in address.lower() or "ঢাকা" in address
    delivery = 60 if is_dhaka else 120
    zone_label = "Inside Dhaka (24 Hrs)" if is_dhaka else "Outside Dhaka (3-4 Days)"
    subtotal = unit_price * qty_int
    total_amt = subtotal + delivery if unit_price > 0 else 0
    order_time = datetime.now().strftime("%d %b %Y, %I:%M %p")
    order_id = f"TB-{int(time.time()) % 100000}"
    existing = load_orders()
    existing.append([order_id, order_time, c_name, phone, address, p_name, qty_int, total_amt, pay_method, "Processing"])
    save_all_orders(existing)
    inv_html = build_invoice(order_id, order_time, c_name, phone, address, zone_label, p_name, qty_int, unit_price, subtotal, delivery, total_amt, pay_method)
    return order_id, total_amt, inv_html


def get_orders_summary():
    orders = load_orders()
    if not orders:
        return "No orders placed yet."
    return "\n".join(
        f"- ID: {r[0]} | Name: {r[2]} | Phone: {r[3]} | Item: {r[5]} (x{r[6]}) | Bill: {r[7]} BDT ({r[8]}) | Status: {r[9]}"
        for r in orders[-25:]
    )


if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False

st.markdown("""
<div class="hero">
  <h1>TECHBAZAR BD — AI COMMERCE SUITE</h1>
  <p>Showroom: Dhanmondi, Dhaka | Hotline: +880 1700-000000 | Delivery: 60 BDT (Dhaka) / 120 BDT (Outside) | COD, bKash, Nagad & Card</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.subheader("Store Control")
    if st.session_state.admin_logged_in:
        st.success("Admin Session: ACTIVE")
        if st.button("Lock & Logout", use_container_width=True):
            st.session_state.admin_logged_in = False
            st.rerun()
    else:
        st.info("Admin Session: LOCKED")

    if st.button("Reset Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_invoice = None
        st.rerun()

    st.divider()
    st.subheader("Live Catalog")
    for item in load_products():
        st.caption(f"**{item[0]}** — BDT {int(item[1]):,} `[{item[2]}]`")

    st.divider()
    if st.button("Check AI Models", use_container_width=True):
        st.write([m.name.replace("models/", "") for m in client.models.list() if "gemini" in m.name])


tab_chat, tab_admin = st.tabs(["Customer AI Concierge", "Executive Admin Portal"])

with tab_admin:
    if not st.session_state.admin_logged_in:
        _, col_mid, _ = st.columns([1, 1.3, 1])
        with col_mid:
            st.markdown("""
            <div class="login-box">
              <h3 style="color:#818cf8; margin:0;">EXECUTIVE ADMIN GATEWAY</h3>
              <p style="color:#94a3b8; font-size:13px;">Enter password to access revenue analytics, order status control, and inventory studio.</p>
            </div>
            """, unsafe_allow_html=True)
            with st.form("login_form"):
                pwd = st.text_input("Administrator Password", type="password", placeholder="admin123")
                if st.form_submit_button("Unlock Executive Dashboard", use_container_width=True):
                    if pwd == ADMIN_PASSWORD:
                        st.session_state.admin_logged_in = True
                        st.rerun()
                    else:
                        st.error("Invalid Administrator Password!")
    else:
        all_orders = load_orders()
        products_list = load_products()
        valid_orders = [o for o in all_orders if o[9] != "Cancelled"]
        total_rev = sum(o[7] for o in valid_orders)
        avg_ord = int(total_rev / len(valid_orders)) if valid_orders else 0
        dig_cnt = sum(1 for o in valid_orders if "cash" not in o[8].lower() and "cod" not in o[8].lower())

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Orders", f"{len(all_orders)}")
        k2.metric("Net Revenue", f"BDT {total_rev:,}")
        k3.metric("Avg Order Value", f"BDT {avg_ord:,}")
        k4.metric("Digital Payments", f"{dig_cnt} / {len(valid_orders)}")

        sub1, sub2, sub3 = st.tabs(["Analytics", "Orders & Invoices", "Inventory Studio"])

        with sub1:
            if valid_orders:
                c1, c2 = st.columns([1.5, 1])
                with c1:
                    st.markdown("#### Revenue by Product (BDT)")
                    p_sales = {}
                    for o in valid_orders:
                        p_sales[o[5]] = p_sales.get(o[5], 0) + o[7]
                    st.bar_chart(p_sales)
                with c2:
                    st.markdown("#### Payment Methods")
                    pay_map = {}
                    for o in valid_orders:
                        pay_map[o[8]] = pay_map.get(o[8], 0) + 1
                    st.bar_chart(pay_map)
            else:
                st.info("No orders yet to display analytics.")

        with sub2:
            f1, f2 = st.columns([2, 1])
            q_search = f1.text_input("Search Order ID, Name, Phone", placeholder="TB-...")
            st_filt = f2.selectbox("Filter Status", ["All", "Processing", "Shipped", "Delivered", "Cancelled"])
            f_orders = [
                o for o in reversed(all_orders)
                if q_search.lower() in f"{o[0]} {o[2]} {o[3]} {o[5]}".lower()
                and (st_filt == "All" or o[9] == st_filt)
            ]
            if f_orders:
                st.dataframe(
                    [{"ID": o[0], "Date": o[1], "Customer": o[2], "Phone": o[3], "Item": f"{o[5]} (x{o[6]})", "Bill": o[7], "Payment": o[8], "Status": o[9]} for o in f_orders],
                    use_container_width=True, hide_index=True
                )
                u1, u2 = st.columns(2)
                oids = [o[0] for o in reversed(all_orders)]
                with u1:
                    st.markdown("##### Update Delivery Status")
                    sel_id = st.selectbox("Order ID", oids, key="u_id")
                    idx = next(i for i, o in enumerate(all_orders) if o[0] == sel_id)
                    sts = ["Processing", "Shipped", "Delivered", "Cancelled"]
                    new_s = st.selectbox("New Status", sts, index=sts.index(all_orders[idx][9]) if all_orders[idx][9] in sts else 0)
                    if st.button("Save Status", use_container_width=True):
                        all_orders[idx][9] = new_s
                        save_all_orders(all_orders)
                        st.success(f"Updated {sel_id} to {new_s}!")
                        st.rerun()
                with u2:
                    st.markdown("##### Re-Download Invoice")
                    inv_id = st.selectbox("Select Order", oids, key="i_id")
                    t_ord = next(o for o in all_orders if o[0] == inv_id)
                    st.download_button(f"Download {inv_id} Invoice", re_invoice(t_ord), f"{inv_id}_invoice.html", "text/html", use_container_width=True)
            else:
                st.info("No matching orders.")

        with sub3:
            p1, p2, p3 = st.columns(3)
            with p1:
                st.markdown("##### Add Product")
                nn = st.text_input("Name", placeholder="Pixel 10 Pro")
                np = st.number_input("Price", min_value=100, step=500, value=60000)
                ns = st.selectbox("Status", ["In Stock", "Out of Stock"])
                if st.button("Add Item", use_container_width=True) and nn.strip():
                    products_list.append([nn.strip(), str(int(np)), ns])
                    save_products(products_list)
                    st.rerun()
            with p2:
                st.markdown("##### Edit Product")
                pnames = [p[0] for p in products_list]
                sp = st.selectbox("Product", pnames)
                p_idx = pnames.index(sp)
                up = st.number_input("New Price", min_value=100, step=500, value=int(products_list[p_idx][1]))
                us = st.selectbox("New Stock", ["In Stock", "Out of Stock"], index=0 if products_list[p_idx][2] == "In Stock" else 1)
                if st.button("Update Item", use_container_width=True):
                    products_list[p_idx] = [sp, str(int(up)), us]
                    save_products(products_list)
                    st.rerun()
            with p3:
                st.markdown("##### Delete Product")
                dp = st.selectbox("Remove Item", pnames, key="dp_key")
                if st.button("Delete Item", use_container_width=True) and len(products_list) > 1:
                    save_products([p for p in products_list if p[0] != dp])
                    st.rerun()


with tab_chat:
    cat_text = "\n".join(f"{i+1}. {p[0]} - {int(p[1]):,} BDT ({p[2]})" for i, p in enumerate(load_products()))
    BOT_RULES = (
        "You are a sales assistant for 'TechBazar BD'. Delivery: 60 BDT inside Dhaka (24h), 120 BDT outside Dhaka. 7-day return. Payment: COD, bKash, Nagad, Card.\n\n"
        f"CATALOG:\n{cat_text}\n\nRECENT ORDERS:\n{get_orders_summary()}\n\n"
        "RULES:\n"
        "- Only sell 'In Stock' items. Ask for Name, Phone, Address, and Payment Method.\n"
        "- When all 4 are given, confirm politely AND end with:\n"
        "[ORDER_CONFIRMED | Name: <Name> | Phone: <Phone> | Address: <Address> | Product: <Product> | Qty: <Qty> | Payment: <Payment>]\n"
        "- For tracking, check RECENT ORDERS and tell the exact Status.\n"
        "- Reply in customer's language (Bangla, English, or Banglish)."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "last_invoice" not in st.session_state:
        st.session_state.last_invoice = None

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if st.session_state.last_invoice:
        st.download_button(
            "Download Official Invoice (HTML / PDF Print)",
            st.session_state.last_invoice["html"],
            f"{st.session_state.last_invoice['id']}_invoice.html",
            "text/html"
        )

    if prompt := st.chat_input("Ask price, place order, or track by Order ID..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        history = [
            types.Content(role=("user" if m["role"] == "user" else "model"), parts=[types.Part.from_text(text=m["content"])])
            for m in st.session_state.messages
        ]

        with st.chat_message("assistant"):
            reply_text = None
            last_err = ""
            for m_name in ["gemini-3.8-flash", "gemini-2.5-flash"]:
                try:
                    res = client.models.generate_content(
                        model=m_name, contents=history, config=types.GenerateContentConfig(system_instruction=BOT_RULES)
                    )
                    reply_text = res.text
                    break
                except Exception as e:
                    last_err = str(e)
                    time.sleep(1)

            if reply_text:
                pat = r"\[ORDER_CONFIRMED\s*\|\s*Name:\s*(.*?)\s*\|\s*Phone:\s*(.*?)\s*\|\s*Address:\s*(.*?)\s*\|\s*Product:\s*(.*?)\s*\|\s*Qty:\s*(.*?)\s*\|\s*Payment:\s*(.*?)\]"
                match = re.search(pat, reply_text)
                clean = re.sub(r"\[ORDER_CONFIRMED.*?\]", "", reply_text).strip()
                if match:
                    cn, cp, ca, cpr, cq, cpay = match.groups()
                    nid, tbdt, ihtml = save_order_to_csv(cn, cp, ca, cpr, cq, cpay)
                    clean += f"\n\n**Order ID:** `{nid}` | **Total Bill:** `BDT {tbdt:,}` | **Payment:** `{cpay}`"
                    st.session_state.last_invoice = {"id": nid, "html": ihtml}
                st.markdown(clean)
                st.session_state.messages.append({"role": "assistant", "content": clean})
                if match:
                    st.rerun()
            else:
                st.error(f"Server busy: {last_err}")