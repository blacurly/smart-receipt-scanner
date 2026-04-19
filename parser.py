import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LineItem:
    description: str
    quantity: Optional[float]
    unit_price: Optional[float]
    total: float


@dataclass
class Receipt:
    store_name: Optional[str] = None
    date: Optional[str] = None
    items: list[LineItem] = field(default_factory=list)
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    total: Optional[float] = None
    raw_text: str = ""


# ── Regex patterns ────────────────────────────────────────────────────────────

# Matches prices like  $12.99  12.99  12,99
_PRICE_RE = re.compile(r"\$?\s*(\d{1,6}[.,]\d{2})")

# Matches dates: 2024-01-15 | 01/15/2024 | 15-Jan-2024
_DATE_RE = re.compile(
    r"\b(\d{4}[-/]\d{2}[-/]\d{2}"       # YYYY-MM-DD
    r"|\d{2}[-/]\d{2}[-/]\d{4}"         # DD/MM/YYYY or MM/DD/YYYY
    r"|\d{1,2}\s+\w{3,9}\s+\d{4})\b",   # 15 January 2024
    re.IGNORECASE,
)

# Keywords that signal summary rows (not line items)
_SUMMARY_KEYWORDS = re.compile(
    r"\b(subtotal|sub-total|tax|vat|gst|total|change|cash|card|tip|discount|"
    r"amount due|balance due)\b",
    re.IGNORECASE,
)

_TOTAL_RE = re.compile(r"\b(total|amount due|balance due)\b", re.IGNORECASE)
_SUBTOTAL_RE = re.compile(r"\b(subtotal|sub-total)\b", re.IGNORECASE)
_TAX_RE = re.compile(r"\b(tax|vat|gst)\b", re.IGNORECASE)


def _to_float(price_str: str) -> float:
    """Normalise '1,234.56' or '1.234,56' → float."""
    s = price_str.replace(" ", "")
    # European format: last separator is comma
    if re.search(r",\d{2}$", s):
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", "")
    return float(s)


# ── Public API ────────────────────────────────────────────────────────────────

def parse_receipt(raw_text: str) -> Receipt:
    """
    Parse raw OCR text into a structured Receipt object.

    Strategy:
      - Line 0 (or first non-empty lines) → store name heuristic
      - Scan for date patterns
      - Every line with a price that isn't a summary keyword → line item
      - Summary keywords → subtotal / tax / total slots
    """
    receipt = Receipt(raw_text=raw_text)
    lines = [l.rstrip() for l in raw_text.splitlines()]
    non_empty = [l for l in lines if l.strip()]

    # ── Store name: first line that has no price ──────────────────────────────
    for line in non_empty[:5]:
        if not _PRICE_RE.search(line):
            receipt.store_name = line.strip()
            break

    # ── Date ─────────────────────────────────────────────────────────────────
    for line in non_empty:
        m = _DATE_RE.search(line)
        if m:
            receipt.date = m.group(0)
            break

    # ── Line items & summary rows ─────────────────────────────────────────────
    for line in non_empty:
        prices = _PRICE_RE.findall(line)
        if not prices:
            continue  # no price on this line — skip

        price_value = _to_float(prices[-1])  # last price on the line

        if _SUMMARY_KEYWORDS.search(line):
            # Route to the right summary bucket
            if _TOTAL_RE.search(line) and not _SUBTOTAL_RE.search(line):
                # Prefer the largest total seen (in case "TOTAL" appears twice)
                if receipt.total is None or price_value > receipt.total:
                    receipt.total = price_value
            elif _SUBTOTAL_RE.search(line):
                receipt.subtotal = price_value
            elif _TAX_RE.search(line):
                receipt.tax = price_value
        else:
            # Line item — strip trailing price(s) to get description
            desc = _PRICE_RE.sub("", line).strip().strip(".")
            desc = re.sub(r"\s{2,}", " ", desc)

            # Try to detect quantity  e.g.  "2 x"  or  "2x"
            qty_match = re.match(r"^(\d+)\s*[xX]\s+", desc)
            qty = float(qty_match.group(1)) if qty_match else None
            if qty_match:
                desc = desc[qty_match.end():]

            receipt.items.append(
                LineItem(
                    description=desc,
                    quantity=qty,
                    unit_price=round(price_value / qty, 2) if qty else None,
                    total=price_value,
                )
            )

    return receipt


def receipt_to_dict(receipt: Receipt) -> dict:
    """Serialise a Receipt to a plain dict (JSON-ready)."""
    return {
        "store_name": receipt.store_name,
        "date": receipt.date,
        "items": [
            {
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "total": item.total,
            }
            for item in receipt.items
        ],
        "subtotal": receipt.subtotal,
        "tax": receipt.tax,
        "total": receipt.total,
    }
