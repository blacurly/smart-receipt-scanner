"""
smart-receipt-scanner · ui.py
================================
Usage:
    streamlit run ui.py
"""

import json
import os
import tempfile
import time
from pathlib import Path

import streamlit as st
from PIL import Image

from preprocess import preprocess_image
from ocr import extract_text
from parser import parse_receipt, receipt_to_dict

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Receipt Scanner",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0f0f0f; color: #f0ede8; }
section[data-testid="stSidebar"] { background: #161616; border-right: 1px solid #2a2a2a; }
h1, h2, h3 { font-family: 'DM Mono', monospace !important; letter-spacing: -0.03em; }

.receipt-card {
    background: #1a1a1a; border: 1px solid #2a2a2a;
    border-radius: 12px; padding: 1.5rem; margin-bottom: 1rem;
}
.receipt-card:hover { border-color: #4ade80; }
.store-name { font-family: 'DM Mono', monospace; font-size: 1.1rem; color: #4ade80; margin: 0; }
.receipt-meta { color: #888; font-size: 0.85rem; margin-top: 0.25rem; }
.total-amount { font-family: 'DM Mono', monospace; font-size: 1.8rem; font-weight: 500; color: #f0ede8; }
.item-row { display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid #222; font-size: 0.9rem; }
.item-row:last-child { border-bottom: none; }
.item-desc { color: #ccc; }
.item-price { font-family: 'DM Mono', monospace; color: #f0ede8; }
.badge-ai { background: #1a3a2a; color: #4ade80; border: 1px solid #4ade80; padding: 2px 8px; border-radius: 20px; font-size: 0.75rem; font-family: 'DM Mono', monospace; }
.badge-ocr { background: #1a1a2a; color: #818cf8; border: 1px solid #818cf8; padding: 2px 8px; border-radius: 20px; font-size: 0.75rem; font-family: 'DM Mono', monospace; }
.summary-bar { background: #1a1a1a; border: 1px solid #2a2a2a; border-radius: 12px; padding: 1.2rem 1.5rem; margin-bottom: 1.5rem; }
.metric-label { color: #888; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.1em; }
.metric-value { font-family: 'DM Mono', monospace; font-size: 1.3rem; color: #f0ede8; }
.stButton > button { background: #4ade80 !important; color: #0f0f0f !important; border: none !important; font-family: 'DM Mono', monospace !important; font-weight: 500 !important; border-radius: 8px !important; }
.stButton > button:hover { background: #22c55e !important; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────

def fmt_currency(amount, currency=""):
    if amount is None:
        return "—"
    symbol = {"USD": "$", "IDR": "Rp", "EUR": "€", "GBP": "£"}.get(currency, "")
    return f"{symbol}{amount:,.2f}"


def run_pipeline(uploaded_file, use_claude: bool, use_vision: bool) -> dict:
    suffix = Path(uploaded_file.name).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getvalue())
        tmp_path = tmp.name

    try:
        if use_claude and use_vision:
            from claude_parser import parse_receipt_with_claude_vision
            result = parse_receipt_with_claude_vision(tmp_path)
            result["_method"] = "claude-vision"
            result["_raw_text"] = "(Vision mode — no OCR text)"
        else:
            img = preprocess_image(tmp_path)
            raw_text = extract_text(img)
            if use_claude:
                from claude_parser import parse_receipt_with_claude
                result = parse_receipt_with_claude(raw_text)
                result["_method"] = "claude-ocr"
            else:
                receipt = parse_receipt(raw_text)
                result = receipt_to_dict(receipt)
                result["_method"] = "regex"
            result["_raw_text"] = raw_text
    finally:
        os.unlink(tmp_path)

    result["_filename"] = uploaded_file.name
    return result


def render_receipt_card(result: dict):
    method = result.get("_method", "regex")
    badge = '<span class="badge-ai">✦ Claude AI</span>' if "claude" in method else '<span class="badge-ocr">◈ Regex OCR</span>'
    currency = result.get("currency") or ""
    store = result.get("store_name") or "Unknown Store"
    date = result.get("date") or "—"
    total = fmt_currency(result.get("total"), currency)

    items_html = ""
    for item in result.get("items", []):
        desc = item.get("description", "")
        price = fmt_currency(item.get("total"), currency)
        qty = f'<span style="color:#888"> ×{int(item["quantity"])}</span>' if item.get("quantity") else ""
        items_html += f'<div class="item-row"><span class="item-desc">{desc}{qty}</span><span class="item-price">{price}</span></div>'

    summary_html = ""
    if result.get("subtotal"):
        summary_html += f'<div class="item-row"><span class="item-desc" style="color:#888">Subtotal</span><span class="item-price" style="color:#888">{fmt_currency(result["subtotal"], currency)}</span></div>'
    if result.get("tax"):
        summary_html += f'<div class="item-row"><span class="item-desc" style="color:#888">Tax</span><span class="item-price" style="color:#888">{fmt_currency(result["tax"], currency)}</span></div>'

    st.markdown(f"""
    <div class="receipt-card">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:1rem">
            <div>
                <p class="store-name">{store}</p>
                <p class="receipt-meta">📅 {date} &nbsp;·&nbsp; 📄 {result.get("_filename","")}</p>
            </div>
            <div style="text-align:right">
                {badge}
                <p class="total-amount" style="margin-top:0.5rem">{total}</p>
            </div>
        </div>
        {items_html}{summary_html}
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        with st.expander("📋 Raw JSON"):
            st.json({k: v for k, v in result.items() if not k.startswith("_")})
    with col2:
        with st.expander("📝 Raw OCR Text"):
            st.text(result.get("_raw_text", ""))


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    st.markdown("---")

    use_claude = st.toggle("Use Claude AI Parser", value=False)
    use_vision = False

    if use_claude:
        use_vision = st.toggle("Claude Vision Mode", value=False,
                               help="Send image directly to Claude — skips OCR. More accurate.")
        api_key = st.text_input("Anthropic API Key", type="password",
                                value=os.environ.get("ANTHROPIC_API_KEY", ""))
        if api_key:
            os.environ["ANTHROPIC_API_KEY"] = api_key

        if use_vision:
            st.info("📸 Image sent directly to Claude. No Tesseract needed.")
        else:
            st.info("🔤 Tesseract extracts text, Claude parses structure.")
    else:
        st.info("🔧 Regex mode: fast, offline, no API key needed.")

    st.markdown("---")
    st.markdown("### 📊 Mode Comparison")
    st.markdown("""
| Mode | Speed | Accuracy |
|---|---|---|
| Regex | ⚡ Fast | ★★☆ |
| Claude + OCR | 🐢 Med | ★★★★ |
| Claude Vision | 🐢 Slow | ★★★★★ |
""")

# ── Main ──────────────────────────────────────────────────────────────────────
st.markdown("# 🧾 Receipt Scanner")
st.markdown('<p style="color:#888; margin-top:-0.5rem">Upload one or more receipts and get structured data instantly.</p>', unsafe_allow_html=True)
st.markdown("---")

uploaded_files = st.file_uploader(
    "Drop receipts here",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True,
    label_visibility="collapsed",
)

if uploaded_files:
    # Thumbnails
    thumb_cols = st.columns(min(len(uploaded_files), 4))
    for i, f in enumerate(uploaded_files):
        with thumb_cols[i % 4]:
            st.image(Image.open(f), caption=f.name, use_container_width=True)

    st.markdown("")
    label = f"Scan {len(uploaded_files)} Receipt{'s' if len(uploaded_files) > 1 else ''}"

    if st.button(label):
        if use_claude and not os.environ.get("ANTHROPIC_API_KEY"):
            st.error("⚠️ Enter your Anthropic API key in the sidebar.")
            st.stop()

        results = []
        progress = st.progress(0, text="Starting…")

        for i, f in enumerate(uploaded_files):
            progress.progress(i / len(uploaded_files), text=f"Scanning {f.name}…")
            try:
                results.append(run_pipeline(f, use_claude, use_vision))
            except Exception as e:
                st.error(f"❌ Failed on **{f.name}**: {e}")

        progress.progress(1.0, text="Done!")
        time.sleep(0.3)
        progress.empty()

        if not results:
            st.stop()

        # Summary
        total_spend = sum(r.get("total") or 0 for r in results)
        total_items = sum(len(r.get("items", [])) for r in results)
        stores = len(set(r.get("store_name") or "?" for r in results))

        st.markdown(f"""
        <div class="summary-bar" style="display:flex; gap:3rem">
            <div><div class="metric-label">Receipts Scanned</div><div class="metric-value">{len(results)}</div></div>
            <div><div class="metric-label">Total Spend</div><div class="metric-value">{fmt_currency(total_spend)}</div></div>
            <div><div class="metric-label">Line Items</div><div class="metric-value">{total_items}</div></div>
            <div><div class="metric-label">Unique Stores</div><div class="metric-value">{stores}</div></div>
        </div>
        """, unsafe_allow_html=True)

        clean = [{k: v for k, v in r.items() if not k.startswith("_")} for r in results]
        st.download_button(
            "⬇ Export All as JSON",
            data=json.dumps(clean, indent=2, ensure_ascii=False),
            file_name="receipts.json",
            mime="application/json",
        )

        st.markdown("---")
        st.markdown("### Results")
        for result in results:
            render_receipt_card(result)

else:
    st.markdown("""
    <div style="text-align:center; padding:4rem 2rem; color:#444">
        <div style="font-size:3rem">🧾</div>
        <p style="font-family:'DM Mono',monospace; margin-top:1rem">No receipts uploaded yet</p>
        <p style="font-size:0.85rem">Supports JPG and PNG · Batch upload supported</p>
    </div>
    """, unsafe_allow_html=True)
