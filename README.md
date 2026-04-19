# 🧾 Smart Receipt Scanner

Extract structured data from receipt images using OCR and Claude AI.
Upload one or multiple receipts — get store name, date, line items, tax, and totals in seconds.

---

## ✨ Features

- **Multi-receipt batch scanning** — upload and process multiple receipts at once
- **Three parsing modes** — choose between speed and accuracy
- **Claude Vision** — send images directly to Claude, no OCR needed
- **Export to JSON** — download all results in one file
- **Streamlit UI** — drag-and-drop web interface
- **CLI support** — run from the terminal for scripting and automation

---

## 🗂 Project Structure

```
receipt-scanner/
├── app.py              # CLI entry point
├── ui.py               # Streamlit web UI
├── preprocess.py       # Image cleanup (grayscale, denoise, deskew)
├── ocr.py              # Tesseract OCR wrapper
├── parser.py           # Regex-based receipt parser
├── claude_parser.py    # Claude AI-powered parser
├── requirements.txt
└── sample_receipt.jpg
```

---

## ⚙️ Installation

### 1. Install Tesseract (system dependency)

**macOS**
```bash
brew install tesseract
```

**Ubuntu / Debian**
```bash
sudo apt install tesseract-ocr
```

**Windows**
Download the installer from [UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki).

### 2. Clone the repo and install Python dependencies

```bash
git clone https://github.com/your-username/smart-receipt-scanner.git
cd smart-receipt-scanner

python -m venv receipt-venv
source receipt-venv/bin/activate      # Windows: receipt-venv\Scripts\activate

pip install -r requirements.txt
```

---

## 🚀 Usage

### Streamlit UI

```bash
streamlit run ui.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser. Drag and drop one or more receipt images, choose a parsing mode from the sidebar, and click **Scan**.

### CLI

```bash
# Basic scan — prints JSON to terminal
python app.py sample_receipt.jpg

# Save result to a file
python app.py sample_receipt.jpg --output result.json

# Save preprocessed debug image
python app.py sample_receipt.jpg --save-debug
```

---

## 🤖 Parsing Modes

| Mode | How it works | Speed | Accuracy | API Key |
|---|---|---|---|---|
| **Regex** | Tesseract OCR + regex patterns | ⚡ Fast | ★★☆ | Not needed |
| **Claude + OCR** | Tesseract extracts text, Claude parses structure | 🐢 Medium | ★★★★ | Required |
| **Claude Vision** | Image sent directly to Claude — no Tesseract | 🐢 Slower | ★★★★★ | Required |

To use Claude modes, get your API key from [console.anthropic.com](https://console.anthropic.com) and either:
- Enter it in the sidebar of the Streamlit UI, or
- Set it as an environment variable:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

---

## 📦 Output Format

All modes return the same JSON schema:

```json
{
  "store_name": "INDOMARET",
  "date": "2024-03-15",
  "items": [
    {
      "description": "Aqua 600ml",
      "quantity": 2,
      "unit_price": 3500,
      "total": 7000
    }
  ],
  "subtotal": 45000,
  "tax": 4500,
  "total": 49500,
  "currency": "IDR"
}
```

---

## 🛠 How It Works

```
Receipt Image
     │
     ▼
preprocess.py   →   Grayscale · Denoise · Adaptive threshold · Deskew
     │
     ▼
ocr.py          →   Tesseract extracts raw text  (skipped in Vision mode)
     │
     ▼
parser.py            Regex-based extraction
   OR
claude_parser.py  →  Claude AI structured extraction
     │
     ▼
Structured JSON  →  UI cards · Export · CLI output
```

---

## 📋 Requirements

```
opencv-python>=4.9
pytesseract>=0.3.10
Pillow>=10.0
numpy>=1.26
anthropic>=0.25
streamlit>=1.35
```

---

## 🔧 Troubleshooting

**`TesseractNotFoundError`**
Tesseract is not on your PATH. Either install it (see above) or set the path manually in `ocr.py`:
```python
pytesseract.pytesseract.tesseract_cmd = r"/usr/local/bin/tesseract"
```

**`missing ScriptRunContext` warnings**
This appears when Streamlit code is run with `python` instead of `streamlit run`. Always use:
```bash
streamlit run ui.py   # ✅ correct
python ui.py          # ❌ triggers warnings
```

**Low OCR accuracy on a receipt**
- Try **Claude Vision mode** for best results
- Make sure the receipt image is well-lit and not blurry
- Run with `--save-debug` to inspect the preprocessed image

---

## 📄 License

MIT
