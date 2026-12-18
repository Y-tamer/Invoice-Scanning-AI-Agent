
import shutil
from pathlib import Path

import pymupdf
import pytesseract

from PIL import Image


# ============================================================
# OCR CONFIGURATION
# ============================================================

MIN_EMBEDDED_TEXT_LENGTH = 30
OCR_DPI_SCALE = 3.0
MIN_EMBEDDED_TEXT_LENGTH = 30

OCR_CONFIG = "--psm 6"

TESSERACT_PATH = shutil.which("tesseract")

if not TESSERACT_PATH:
    windows_path = Path(
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    if windows_path.exists():
        TESSERACT_PATH = str(windows_path)

if TESSERACT_PATH:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# ============================================================
# OCR LANGUAGE
# ============================================================

def get_ocr_language() -> str:
    available_languages = set(
        pytesseract.get_languages(config="")
    )

    if {"eng", "ara"}.issubset(available_languages):
        return "eng+ara"

    if "eng" in available_languages:
        return "eng"

    if available_languages:
        return next(iter(available_languages))

    raise ValueError(
        "No Tesseract language data is installed."
    )


# Detect installed languages once.
OCR_LANGUAGE = None

if TESSERACT_PATH:
    OCR_LANGUAGE = get_ocr_language()


# ============================================================
# OCR PAGE
# ============================================================

def extract_text_with_ocr(page) -> str:
    if not TESSERACT_PATH:
        raise ValueError(
            "Tesseract executable was not found. "
            "Please install Tesseract OCR."
        )

    matrix = pymupdf.Matrix(
        OCR_DPI_SCALE,
        OCR_DPI_SCALE
    )

    pixmap = page.get_pixmap(
        matrix=matrix,
        alpha=False
    )

    # Convert Pixmap directly into a Pillow image.
    # This avoids intermediate PNG encoding and decoding.
    image = Image.frombytes(
        "RGB",
        [pixmap.width, pixmap.height],
        pixmap.samples
    )

    return pytesseract.image_to_string(
        image,
        lang=OCR_LANGUAGE,
        config=OCR_CONFIG
    ).strip()


# ============================================================
# MAIN PDF TEXT EXTRACTION
# ============================================================

def extract_text_from_pdf(file_path: str) -> str:
    extracted_text = []

    try:
        with pymupdf.open(file_path) as pdf:

            for page_number, page in enumerate(
                pdf,
                start=1
            ):

                page_text = page.get_text("text").strip()

                # Use embedded text when available.
                # Otherwise, fall back to OCR.
                if len(page_text) >= MIN_EMBEDDED_TEXT_LENGTH:
                    extraction_method = "PDF TEXT"

                else:
                    page_text = extract_text_with_ocr(page)
                    extraction_method = "OCR"

                if page_text:
                    extracted_text.append(
                        f"--- Page {page_number} "
                        f"({extraction_method}) ---\n"
                        f"{page_text}"
                    )

        final_text = "\n\n".join(extracted_text)

        if not final_text.strip():
            raise ValueError(
                "No text could be extracted from the PDF."
            )

        return final_text

    except Exception as e:
        raise ValueError(
            f"Failed to extract PDF text: {str(e)}"
        ) from e
