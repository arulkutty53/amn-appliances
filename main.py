import streamlit as st
import json
import os
import sqlite3
import base64
from datetime import datetime
from supabase import create_client, Client

# பேஜ் செட்டப் (மொபைல் திரைக்கு ஏத்த மாதிரி அமைப்பது)
st.set_page_config(page_title="A M N Appliances - Mobile Billing", page_icon="📝", layout="centered")

# கிளவுட் மெமரி கனெக்ஷன்
SUPABASE_URL = "https://fufubhotngcyaqzyweox.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImZ1ZnViaG90bmdjeWFxenl3ZW94Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODI0NzkzMDEsImV4cCI6MjA5ODA1NTMwMX0.F_3xBxI0G4BGnPbYfVbxUQg8TPiEVKvoBg_qvXs8K-8"
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

DB_FILE = "billing_system.db"
CONFIG_FILE = "company_settings.json"

# எண்களை எழுத்துக்களாக மாற்றும் என்ஜின்
def number_to_words(amt):
    try:
        amt = round(amt, 2)
        w = int(amt)
        f = int(round((amt - w) * 100))
        def to_words(n):
            u = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", 
                 "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
            t = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
            if n < 20: return u[n]
            if n < 100: return t[n // 10] + (" " + u[n % 10] if n % 10 else "")
            if n < 1000: return u[n // 100] + " Hundred" + (" and " + to_words(n % 100) if n % 100 else "")
            if n < 100000: return to_words(n // 1000) + " Thousand " + to_words(n % 1000)
            if n < 10000000: return to_words(n // 100000) + " Lakh " + to_words(n % 100000)
            return to_words(n // 10000000) + " Crore " + to_words(n % 10000000)
        ww = to_words(w).strip()
        if not ww: ww = "Zero"
        res = f"Rupees {ww} Only"
        if f > 0:
            ff = to_words(f).strip()
            res = f"Rupees {ww} and {ff} Paise Only"
        return " ".join(res.split())
    except: return ""

# செட்டிங்ஸ் லோடு செய்தல்
def load_settings():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f: return json.load(f)
    return {
        "company_title": "A M N APPLIANCES", "company_subtitle_en": "Avinashi, Tamil Nadu, India", "company_subtitle_ta": "அவினாசி, தமிழ்நாடு, இந்தியா",
        "phone": "98765 43210", "email": "yourcompany@gmail.com", "gst": "33XXXXXXXXXXXXX", "bank_name": "Bank Name", "account_no": "00000000000",
        "ifsc_code": "IFSC0000000", "terms_en": "1. Goods once sold will not be taken back.", "terms_ta": "1. விற்கப்பட்ட பொருட்கள் திரும்பப் பெறப்பட மாட்டாது.", "logo_path": ""
    }

settings = load_settings()

# கிளவுடில் இருந்து கஸ்டமர் & பொருட்களை எடுக்கும் வசதி
def get_cloud_customers():
    try:
        res = supabase.table("customers").select("name, address, phone").execute()
        return res.data
    except: return []

def get_cloud_items():
    try:
        res = supabase.table("items").select("description, rate").execute()
        return res.data
    except: return []

# மெமரி ஸ்டோரேஜ் (ஆப் மூடினாலும் பொருட்கள் அழியாமல் இருக்க)
if "items_list" not in st.session_state:
    st.session_state.items_list = []

st.title("A M N Appliances 📝")
st.subheader("Smart Mobile Billing System")

# 1. மொழித் தேர்வு
lang = st.radio("1. Select Language / மொழித் தேர்வு:", ["English", "Tamil (தமிழ்)"], horizontal=True)
is_tamil = lang == "Tamil (தமிழ்)"

# 2. ஆவண வகை
doc_type = st.radio("2. Document Type / ஆவண வகை:", ["INVOICE", "QUOTATION"], horizontal=True)
prefix = "INV" if doc_type == "INVOICE" else "QTN"
doc_no_label = "Invoice No:" if doc_type == "INVOICE" else "Quotation Ref:"

# கிளவுட் டேட்டாவை லோடு செய்தல்
cloud_custs = get_cloud_customers()
cust_names = ["-- Select Customer --"] + [c["name"] for c in cloud_custs]

# 3. வாடிக்கையாளர் விவரங்கள்
st.markdown("### 3. Customer Details / வாடிக்கையாளர் விவரங்கள்")
selected_cust = st.selectbox("Customer Name:", cust_names)

cust_addr = ""
cust_phone = ""
if selected_cust != "-- Select Customer --":
    for c in cloud_custs:
        if c["name"] == selected_cust:
            cust_addr = c["address"]
            cust_phone = c["phone"]

cust_name_input = st.text_input("Or Enter New Name:", value="" if selected_cust == "-- Select Customer --" else selected_cust)
addr_input = st.text_input("Address:", value=cust_addr)
phone_input = st.text_input("Phone:", value=cust_phone)

# 4. பொருட்கள் விவரங்கள்
st.markdown("### 4. Item Input / பொருட்கள் மற்றும் சேவை விவரங்கள்")
cloud_items = get_cloud_items()
item_descs = ["-- Select Item --"] + [i["description"] for i in cloud_items]

selected_item = st.selectbox("Description:", item_descs)
item_rate = 0.0
if selected_item != "-- Select Item --":
    for i in cloud_items:
        if i["description"] == selected_item:
            item_rate = float(i["rate"])

desc_input = st.text_input("Or Enter New Description:", value="" if selected_item == "-- Select Item --" else selected_item)
qty_input = st.number_input("Qty:", min_value=1, value=1, step=1)
unit_input = st.selectbox("Unit:", ["Nos", "Mtr", "Ft"])
rate_input = st.number_input("Rate (₹):", min_value=0.0, value=item_rate, step=50.0)

if st.button("➕ Add Item (பொருளைச் சேர்)"):
    final_desc = desc_input.strip()
    if final_desc:
        amt = qty_input * rate_input
        sno = len(st.session_state.items_list) + 1
        st.session_state.items_list.append({"sno": sno, "desc": final_desc, "qty": qty_input, "unit": unit_input, "rate": rate_input, "amount": amt})
        st.success(f"Added: {final_desc}")

# ஆட் செய்யப்பட்ட பொருட்கள் அட்டவணை
if st.session_state.items_list:
    st.markdown("#### Added Items:")
    for index, itm in enumerate(st.session_state.items_list):
        st.write(f"**{itm['sno']}. {itm['desc']}** - {itm['qty']} {itm['unit']} x ₹{itm['rate']:.2f} = **₹{itm['amount']:.2f}**")
    
    if st.button("❌ Clear All Items (அனைத்தையும் நீக்கு)"):
        st.session_state.items_list = []
        st.rerun()

notes_input = st.text_input("Notes / குறிப்புகள்:", value="")
gst_on = st.checkbox("GST ON (18% GST வரிகளைச் சேர்)", value=True)

# 5. பில் பிரிண்ட் எடுக்கும் அசல் லேஅவுட் என்ஜின்
if st.button("🖨️ Generate & Download Bill / பில் தயார் செய்க", type="primary"):
    final_name = cust_name_input.strip()
    if not final_name or not st.session_state.items_list:
        st.error("தயவுசெய்து வாடிக்கையாளர் பெயர் மற்றும் ஏதேனும் ஒரு பொருளைச் சேர்க்கவும்!")
    else:
        subtotal = sum(item["amount"] for item in st.session_state.items_list)
        
        labels = {
            "cust_details": "வாடிக்கையாளர் விவரங்கள்" if is_tamil else "CUSTOMER DETAILS",
            "bill_details": "விவரங்கள்" if is_tamil else "DETAILS",
            "name": "பெயர்" if is_tamil else "Name", "address": "முகவரி" if is_tamil else "Address", "phone": "தொலைபேசி" if is_tamil else "Phone",
            "date_lbl": "தேதி" if is_tamil else "Date", "sno": "வ.எண்" if is_tamil else "S.No", "item_name": "பொருளின் பெயர் / சேவை விவரம்" if is_tamil else "Item Name",
            "qty": "அளவு" if is_tamil else "Qty / Unit", "rate": "விலை" if is_tamil else "Rate", "amount": "தொகை" if is_tamil else "Amount",
            "notes_title": "குறிப்புகள் (NOTES)" if is_tamil else "NOTES", "subtotal_lbl": "இடைத்தொகை" if is_tamil else "Subtotal",
            "total_lbl": "மொத்தம்" if is_tamil else "Total", "round_off": "மதிப்பு திருத்தம்" if is_tamil else "Round Off",
            "terms_title": "நிபந்தனைகள்:" if is_tamil else "Terms:", "bank_title": "வங்கி விவரங்கள் (BANK DETAILS)" if is_tamil else "BANK DETAILS",
            "bank_name_lbl": "வங்கி பெயர்" if is_tamil else "Bank Name", "acc_no_lbl": "கணக்கு எண்" if is_tamil else "Account No",
            "ifsc_lbl": "IFSC குறியீடு" if is_tamil else "IFSC Code", "auth_sign": "(Signature / Stamp)"
        }

        if gst_on:
            gst_val = subtotal * 0.18
            total = subtotal + gst_val
            gst_row_html = f"<tr><td style='border: 1px solid #bdc3c7; padding: 6px; font-weight: bold; color: #002d62;'>GST (18%)</td><td style='border: 1px solid #bdc3c7; padding: 6px; text-align: center; color: #002d62;'>:</td><td style='border: 1px solid #bdc3c7; padding: 6px; text-align: right; font-weight: bold;'>{gst_val:,.2f}</td></tr>"
        else:
            total = subtotal
            gst_row_html = ""

        amount_in_words_text = number_to_words(total)
        sub_title = settings['company_subtitle_ta'] if is_tamil else settings['company_subtitle_en']
        comp_terms = settings['terms_ta'] if is_tamil else settings['terms_en']
        user_note = notes_input if notes_input.strip() else ("இங்கே குறிப்புகளை எழுதிக்கொள்ளலாம்..." if is_tamil else "Enter notes here...")

        table_rows_html = ""
        for item in st.session_state.items_list:
            table_rows_html += f"<tr><td style='text-align: center; padding: 6px; border-right: 1px solid #bdc3c7; border-left: 1px solid #bdc3c7;'>{item['sno']}.</td><td style='font-weight: bold; padding: 6px; border-right: 1px solid #bdc3c7;'>{item['desc']}</td><td style='text-align: center; padding: 6px; border-right: 1px solid #bdc3c7;'>{item['qty']} {item['unit']}</td><td style='text-align: right; padding: 6px; border-right: 1px solid #bdc3c7;'>{item['rate']:,.2f}</td><td style='text-align: right; font-weight: bold; padding: 6px; border-right: 1px solid #bdc3c7;'>{item['amount']:,.2f}</td></tr>"

        # அசல் பிரீமியம் எச்டிஎம்எல் பில் டிசைன்
        html_content = f"""
        <html>
        <head><meta charset="UTF-8">
        <style>
            * {{ box-sizing: border-box; }}
            body {{ font-family: 'Nirmala UI', 'Arial', sans-serif; padding: 10px; }}
            .invoice-box {{ width: 100%; border: 3px solid #002d62; padding: 15px; background-color: #fff; }}
            .company-name {{ font-size: 24pt; font-weight: bold; color: #002d62; }}
            .blue-bar-title {{ font-size: 11pt; font-weight: bold; color: #002d62; border-bottom: 2px solid #002d62; padding-bottom: 3px; margin-bottom: 8px; text-transform: uppercase; }}
            .details-table {{ width: 100%; border-collapse: collapse; margin-bottom: 15px; }}
            .details-table td {{ border: 1px solid #bdc3c7; padding: 8px; vertical-align: top; width: 50%; }}
            .inner-fields td {{ border: none !important; padding: 2px 0 !important; }}
            .main-items-table {{ width: 100%; border-collapse: collapse; margin-bottom: 15px; }}
            .main-items-table th {{ border: 1px solid #bdc3c7; background-color: #e6eef8; color: #002d62; font-weight: bold; padding: 8px; text-align: center; }}
            .main-items-table td {{ border-left: 1px solid #bdc3c7; border-right: 1px solid #bdc3c7; border-bottom: 1px solid #bdc3c7; padding: 8px; font-size: 11pt; }}
            .bottom-layout-table {{ width: 100%; border-collapse: collapse; margin-bottom: 15px; }}
            .bottom-layout-table td {{ border: 1px solid #bdc3c7; padding: 8px; vertical-align: top; }}
            .total-side-table {{ width: 100%; border-collapse: collapse; }}
            .total-side-table td {{ border: 1px solid #bdc3c7; padding: 6px; }}
            .words-box-gap {{ width: 100%; border: 2px solid #002d62; padding: 8px 10px; margin-bottom: 15px; font-size: 11pt; background-color: #fafbfc; }}
        </style>
        </head>
        <body>
            <div class="invoice-box">
                <table style="width:100%;">
                    <tr>
                        <td>
                            <div class="company-name">{settings['company_title']}</div>
                            <div style="font-size:11pt; color: #555;">{sub_title}<br>Phone: {settings['phone']} &nbsp;|&nbsp; GST: {settings['gst']}</div>
                        </td>
                    </tr>
                </table>
                <div style="border-top: 1.5px solid #002d62; border-bottom: 1.5px solid #002d62; padding: 6px; margin: 10px 0; font-size: 11pt;">
                    <table style="width: 100%;">
                        <tr>
                            <td><strong>{doc_no_label} AMN-{prefix}-MOBILE</strong></td>
                            <td style="text-align: right;"><strong>{labels['date_lbl']}:</strong> {datetime.now().strftime('%d-%m-%Y')}</td>
                        </tr>
                    </table>
                </div>
                <table class="details-table">
                    <tr>
                        <td>
                            <div class="blue-bar-title">{labels['cust_details']}</div>
                            <table class="inner-fields" style="width: 100%;">
                                <tr><td style="width: 80px;"><strong>{labels['name']}</strong></td><td>: {final_name}</td></tr>
                                <tr><td><strong>{labels['address']}</strong></td><td>: {addr_input}</td></tr>
                                <tr><td><strong>{labels['phone']}</strong></td><td>: {phone_input}</td></tr>
                            </table>
                        </td>
                        <td>
                            <div class="blue-bar-title">{labels['bill_details']}</div>
                            <table class="inner-fields" style="width: 100%;">
                                <tr><td style="width: 100px;"><strong>{doc_type} #</strong></td><td>: MOBILE</td></tr>
                                <tr><td><strong>{labels['date_lbl']}</strong></td><td>: {datetime.now().strftime('%d-%m-%Y')}</td></tr>
                            </table>
                        </td>
                    </tr>
                </table>
                <table class="main-items-table">
                    <thead>
                        <tr>
                            <th style="width: 8%;">{labels['sno']}</th>
                            <th style="width: 55%;">{labels['item_name']}</th>
                            <th style="width: 15%;">{labels['qty']}</th>
                            <th style="width: 10%;">{labels['rate']}</th>
                            <th style="width: 12%;">{labels['amount']}</th>
                        </tr>
                    </thead>
                    <tbody>
                        {table_rows_html}
                    </tbody>
                </table>
                <table class="bottom-layout-table">
                    <tr>
                        <td style="width: 55%;">
                            <div class="blue-bar-title">{labels['notes_title']}</div>
                            <div style="font-size: 10.5pt; color: #555; min-height: 30px;">{user_note}</div>
                            <div style="border-top: 1px dashed #bdc3c7; padding-top: 4px; font-size: 9pt; color: #7f8c8d;"><strong>{labels['terms_title']}</strong><br>{comp_terms}</div>
                        </td>
                        <td style="width: 45%; padding: 0;">
                            <table class="total-side-table">
                                <tr><td>{labels['subtotal_lbl']}</td><td style="text-align: right;">{subtotal:,.2f}</td></tr>
                                {gst_row_html}
                                <tr style="background-color: #f8f9fa; font-weight: bold; color: #002d62;"><td>{labels['total_lbl']}</td><td style="text-align: right;">{total:,.2f}</td></tr>
                                <tr><td>{labels['round_off']}</td><td style="text-align: right;">{total:,.2f}</td></tr>
                            </table>
                        </td>
                    </tr>
                </table>
                <div class="words-box-gap">
                    <strong>Amount in Words:</strong> <span style="color: #002d62; font-weight: bold;">{amount_in_words_text}</span>
                </div>
                <table class="bottom-layout-table" style="margin-bottom: 0;">
                    <tr>
                        <td style="width: 50%;">
                            <div class="blue-bar-title">{labels['bank_title']}</div>
                            <div style="font-size: 10pt; color: #555; line-height: 1.4;">
                                <strong>{labels['bank_name_lbl']}:</strong> {settings['bank_name']}<br>
                                <strong>{labels['acc_no_lbl']}:</strong> {settings['account_no']}<br>
                                <strong>{labels['ifsc_lbl']}:</strong> {settings['ifsc_code']}
                            </div>
                        </td>
                        <td style="width: 50%; text-align: center; vertical-align: bottom;">
                            <div style="font-size: 9.5pt; font-weight: bold; color: #002d62; margin-bottom: 35px;">For {settings['company_title']}</div>
                            <div style="font-size: 10pt; color: #7f8c8d;">{labels['auth_sign']}</div>
                        </td>
                    </tr>
                </table>
            </div>
            <!-- மொபைலில் பிரிண்ட் செய்ய தூண்டும் கமாண்ட் -->
            <script>window.print();</script>
        </body>
        </html>
        """
        
        # ஆன்லைன் கிளவுடில் சேமித்தல் (Supabase-க்கு டேட்டாவை அனுப்புவது)
        try:
            supabase.table("customers").insert({"name": final_name, "address": addr_input, "phone": phone_input}).execute()
            for item in st.session_state.items_list:
                supabase.table("items").insert({"description": item["desc"], "rate": float(item["rate"])}).execute()
        except: pass
        
        # HTML கோடை நேரடியாக பிரவுசருக்கு அனுப்பி பிரிண்ட் எடுக்க வைப்பது
        b64 = base64.b64encode(html_content.encode('utf-8')).decode()
        href = f'<a href="data:text/html;base64,{b64}" download="{prefix}_MOBILE_{final_name}.html" style="font-size: 20px; color: green; font-weight: bold;">📥 CLICK HERE TO DOWNLOAD & PRINT BILL</a>'
        st.markdown(href, unsafe_allow_html=True)
        st.success("பில் வெற்றிகரமாகத் தயார் செய்யப்பட்டது! மேலே இருக்கும் பச்சை நிற லிங்க்கை கிளிக் செய்து பில்லை டவுன்லோட் செய்து கொள்ளுங்கள் அருளாரே!")
