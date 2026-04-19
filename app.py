"""
smart-receipt-scanner · app.py
================================
Usage:
    python app.py sample_receipt.jpg
    python app.py sample_receipt.jpg --save-debug --output result.json
"""

import argparse
import json
import sys
from pathlib import Path

from preprocess import preprocess_image, save_preprocessed
from ocr import extract_text, get_word_confidences
from parser import parse_receipt, receipt_to_dict


def scan_receipt(
    image_path: str,
    save_debug: bool = False,
    output_path: str | None = None,
) -> dict:
    """
    Full pipeline: image → preprocessed → OCR → parsed receipt dict.

    Args:
        image_path:   Path to the receipt image (.jpg / .png).
        save_debug:   If True, saves the preprocessed image as *_debug.png.
        output_path:  If provided, writes the JSON result to this file.

    Returns:
        A dict with store_name, date, items, subtotal, tax, total.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    print(f"[1/3] Preprocessing  →  {path.name}")
    img = preprocess_image(str(path))

    if save_debug:
        debug_path = path.stem + "_debug.png"
        save_preprocessed(img, debug_path)
        print(f"      Debug image saved → {debug_path}")

    print("[2/3] Running OCR …")
    raw_text = extract_text(img)

    # Optional: print low-confidence words as a warning
    confidences = get_word_confidences(img)
    low_conf = [w for w in confidences if w["conf"] < 60]
    if low_conf:
        words = ", ".join(w["text"] for w in low_conf[:10])
        print(f"      ⚠  Low-confidence words: {words}")

    print("[3/3] Parsing receipt …")
    receipt = parse_receipt(raw_text)
    result = receipt_to_dict(receipt)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"\n✅  Result saved → {output_path}")
    else:
        print("\n── Parsed Receipt ──────────────────────────")
        print(json.dumps(result, indent=2, ensure_ascii=False))

    return result


# ── CLI ───────────────────────────────────────────────────────────────────────

def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Smart Receipt Scanner — extract structured data from receipt images."
    )
    p.add_argument("image", help="Path to the receipt image")
    p.add_argument(
        "--save-debug", action="store_true",
        help="Save the preprocessed image for inspection"
    )
    p.add_argument(
        "--output", metavar="FILE",
        help="Write JSON result to FILE instead of stdout"
    )
    return p


if __name__ == "__main__":
    args = _build_parser().parse_args()
    try:
        scan_receipt(
            image_path=args.image,
            save_debug=args.save_debug,
            output_path=args.output,
        )
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
