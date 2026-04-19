import cv2
import numpy as np


def preprocess_image(image_path: str) -> np.ndarray:
    """
    Load and clean a receipt image for better OCR accuracy.

    Steps:
      1. Load the image in grayscale
      2. Denoise to remove scanner/camera noise
      3. Apply adaptive thresholding to binarize text
      4. Deskew if the receipt is slightly tilted

    Returns a processed image as a NumPy array.
    """
    # 1. Load as grayscale
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(f"Could not load image: {image_path}")

    # 2. Denoise
    img = cv2.fastNlMeansDenoising(img, h=30)

    # 3. Adaptive threshold — handles uneven lighting on receipts
    img = cv2.adaptiveThreshold(
        img,
        maxValue=255,
        adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        thresholdType=cv2.THRESH_BINARY,
        blockSize=31,
        C=15,
    )

    # 4. Deskew
    img = _deskew(img)

    return img


def _deskew(img: np.ndarray) -> np.ndarray:
    """Rotate the image to correct minor skew."""
    coords = np.column_stack(np.where(img < 128))  # dark pixels
    if len(coords) == 0:
        return img

    angle = cv2.minAreaRect(coords)[-1]

    # minAreaRect returns angles in [-90, 0); normalise to small tilt
    if angle < -45:
        angle = 90 + angle

    if abs(angle) < 0.5:  # skip if almost straight
        return img

    (h, w) = img.shape
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )
    return rotated


def save_preprocessed(img: np.ndarray, output_path: str) -> None:
    """Optionally save the preprocessed image for debugging."""
    cv2.imwrite(output_path, img)
