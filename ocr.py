import pytesseract
from PIL import Image
import numpy as np
import cv2


# If Tesseract is not on PATH, set it explicitly:
# pytesseract.pytesseract.tesseract_cmd = r"/usr/bin/tesseract"


def extract_text(img: np.ndarray) -> str:
    """
    Run Tesseract OCR on a preprocessed (NumPy) image.

    Uses PSM 6 (assume a single uniform block of text) which works
    well for receipts printed in a single column.

    Returns the raw extracted text string.
    """
    # Convert NumPy array → PIL Image for pytesseract
    pil_img = Image.fromarray(img)

    custom_config = r"--oem 3 --psm 6"
    text = pytesseract.image_to_string(pil_img, config=custom_config)
    return text


def extract_text_from_path(image_path: str) -> str:
    """
    Convenience wrapper: run OCR directly on a file path
    (no preprocessing — use this for quick testing only).
    """
    return pytesseract.image_to_string(
        Image.open(image_path), config=r"--oem 3 --psm 6"
    )


def get_word_confidences(img: np.ndarray) -> list[dict]:
    """
    Return per-word OCR confidence scores.
    Useful for highlighting low-confidence extractions.

    Returns a list of dicts: [{text, conf, left, top, width, height}, ...]
    """
    pil_img = Image.fromarray(img)
    data = pytesseract.image_to_data(
        pil_img, config=r"--oem 3 --psm 6", output_type=pytesseract.Output.DICT
    )

    words = []
    for i, word in enumerate(data["text"]):
        if word.strip() and int(data["conf"][i]) > 0:
            words.append(
                {
                    "text": word,
                    "conf": int(data["conf"][i]),
                    "left": data["left"][i],
                    "top": data["top"][i],
                    "width": data["width"][i],
                    "height": data["height"][i],
                }
            )
    return words
