"""
claude_parser.py
=================
AI-powered receipt parser using the Anthropic Claude API.
Replaces the regex-based parser.py for significantly better accuracy,
especially on messy, handwritten, or non-standard receipts.

Usage:
    from claude_parser import parse_receipt_with_claude
    result = parse_receipt_with_claude(raw_ocr_text)
"""

import json
import os
import anthropic

# ── Client (reads ANTHROPIC_API_KEY from environment) ────────────────────────
_client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

_SYSTEM_PROMPT = """
You are a receipt data extraction assistant.
You will receive raw OCR text from a scanned receipt (possibly noisy or imperfect).
Your job is to extract structured data and return ONLY a valid JSON object — no prose, no markdown fences.

The JSON must follow this exact schema:
{
  "store_name": string or null,
  "date": string or null,          // ISO format YYYY-MM-DD preferred
  "items": [
    {
      "description": string,
      "quantity": number or null,
      "unit_price": number or null,
      "total": number
    }
  ],
  "subtotal": number or null,
  "tax": number or null,
  "total": number or null,
  "currency": string or null        // e.g. "USD", "IDR", "EUR"
}

Rules:
- Fix obvious OCR errors (e.g. "0" vs "O", "1" vs "l")
- Amounts must be plain numbers (not strings): 12.99 not "$12.99"
- If a field cannot be determined, use null
- Do not invent data — only extract what is present
- Return ONLY the JSON object, nothing else
""".strip()


def parse_receipt_with_claude(raw_text: str) -> dict:
    """
    Send raw OCR text to Claude and return a structured receipt dict.

    Args:
        raw_text: The raw string output from Tesseract OCR.

    Returns:
        A dict matching the receipt schema above.

    Raises:
        ValueError: If Claude returns non-parseable JSON.
        anthropic.APIError: On API failures.
    """
    message = _client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Here is the raw OCR text from a receipt:\n\n{raw_text}",
            }
        ],
    )

    response_text = message.content[0].text.strip()

    # Strip accidental markdown fences if present
    if response_text.startswith("```"):
        response_text = response_text.split("```")[1]
        if response_text.startswith("json"):
            response_text = response_text[4:]
        response_text = response_text.strip()

    try:
        return json.loads(response_text)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Claude returned invalid JSON: {e}\nRaw response:\n{response_text}"
        )


def parse_receipt_with_claude_vision(image_path: str) -> dict:
    """
    Send the receipt IMAGE directly to Claude Vision — skips OCR entirely.
    Better accuracy for complex or handwritten receipts.

    Args:
        image_path: Path to a .jpg or .png receipt image.

    Returns:
        A dict matching the receipt schema above.
    """
    import base64
    from pathlib import Path

    image_data = Path(image_path).read_bytes()
    b64 = base64.standard_b64encode(image_data).decode("utf-8")

    suffix = Path(image_path).suffix.lower()
    media_type = "image/jpeg" if suffix in (".jpg", ".jpeg") else "image/png"

    message = _client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": "Please extract all receipt data from this image.",
                    },
                ],
            }
        ],
    )

    response_text = message.content[0].text.strip()

    if response_text.startswith("```"):
        response_text = response_text.split("```")[1]
        if response_text.startswith("json"):
            response_text = response_text[4:]
        response_text = response_text.strip()

    try:
        return json.loads(response_text)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Claude returned invalid JSON: {e}\nRaw response:\n{response_text}"
        )