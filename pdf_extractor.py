import pdfplumber
import re

# ============================================
# MAIN FUNCTION: PDF → CLEAN TEXT
# ============================================

def extract_pdf_text(pdf_path: str) -> str:
    """
    Extracts text from ANY resume PDF.
    Uses normal PDF parsing first, and falls back to OCR if needed.
    """

    text_chunks = []

    try:
        # Primary extraction using pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                extracted_text = page.extract_text() or ""
                text_chunks.append(extracted_text)
    except Exception as e:
        print(f"⚠️ PDF extraction failed: {e}")
        text_chunks = []

    # Join pages
    combined_text = "\n".join(text_chunks).strip()

    # If extraction returned EMPTY → try OCR
    if combined_text == "":
        print("🔄 Falling back to OCR…")
        try:
            return extract_pdf_ocr(pdf_path)
        except Exception as e:
            raise RuntimeError(f"OCR also failed: {e}")

    # Clean extracted text
    return clean_pdf_text(combined_text)


# ============================================
# CLEANING FUNCTION
# ============================================

def clean_pdf_text(text: str) -> str:
    """
    Cleans common formatting issues in PDF. Makes it
    easier for candidate_pdf_agent to parse.
    """

    # Replace unicode bullets with hyphens
    text = re.sub(r"[•●▪■□▶→]", "-", text)

    # Remove multiple spaces
    text = re.sub(r" {2,}", " ", text)

    # Normalize dashes
    text = text.replace("–", "-").replace("—", "-")

    # Remove extra blank lines
    text = re.sub(r"\n{2,}", "\n", text)

    return text.strip()


# ============================================
# OPTIONAL: OCR FALLBACK FOR SCANNED PDFs
# ============================================

def extract_pdf_ocr(pdf_path: str) -> str:
    from pdf2image import convert_from_path
    import pytesseract

    images = convert_from_path(pdf_path)
    ocr_text = ""

    for img in images:
        ocr_text += pytesseract.image_to_string(img) + "\n"

    return clean_pdf_text(ocr_text)
