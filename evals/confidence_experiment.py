
import json
import time
from pathlib import Path
from statistics import mean

import cv2
import numpy as np
import pymupdf
import pytesseract

from PIL import Image


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_PATH = PROJECT_ROOT / "evals" / "scanned_invoices.json"
PDF_FOLDER = PROJECT_ROOT / "data" / "scanned_pdfs"

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

DPI_SCALE = 3.0
PSM_MODE = 6
SAMPLE_SIZE = 10

OCR_CONFIG = f"--psm {PSM_MODE}"


# ============================================================
# LOAD DATASET
# ============================================================

def load_invoices():

    invoices = []

    with open(DATASET_PATH, "r", encoding="utf-8") as file:

        for line in file:

            if line.strip():
                invoices.append(json.loads(line))

            if len(invoices) == SAMPLE_SIZE:
                break

    return invoices


# ============================================================
# IMAGE RENDERING
# ============================================================

def render_pdf(pdf_path):

    images = []

    with pymupdf.open(pdf_path) as pdf:

        for page in pdf:

            pixmap = page.get_pixmap(
                matrix=pymupdf.Matrix(DPI_SCALE, DPI_SCALE),
                alpha=False
            )

            image = Image.frombytes(
                "RGB",
                [pixmap.width, pixmap.height],
                pixmap.samples
            )

            images.append(np.array(image))

    return images


# ============================================================
# IMAGE PREPROCESSING
# ============================================================

def deskew_image(image):

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_RGB2GRAY
    )

    # Identify dark pixels that may belong to text.
    coordinates = np.column_stack(
        np.where(gray < 200)
    )

    if len(coordinates) < 100:
        return image

    angle = cv2.minAreaRect(coordinates)[-1]

    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    # Ignore tiny rotations to avoid unnecessary processing.
    if abs(angle) < 0.5:
        return image

    height, width = image.shape[:2]

    center = (width // 2, height // 2)

    rotation_matrix = cv2.getRotationMatrix2D(
        center,
        angle,
        1.0
    )

    rotated = cv2.warpAffine(
        image,
        rotation_matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )

    return rotated


def adaptive_threshold(image):

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_RGB2GRAY
    )

    processed = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11
    )

    return processed


# ============================================================
# OCR
# ============================================================

def run_ocr(image):

    return pytesseract.image_to_string(
        image,
        lang="eng",
        config=OCR_CONFIG
    )


# ============================================================
# NORMALIZATION AND FIELD MATCHING
# ============================================================

def normalize_text(value):

    import re

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


def normalize_number(value):

    import re

    return re.sub(
        r"\D",
        "",
        str(value)
    )


def check_text_match(expected, actual):

    expected_normalized = normalize_text(expected)
    actual_normalized = normalize_text(actual)

    return expected_normalized in actual_normalized


def check_number_match(expected, actual):

    expected_normalized = normalize_number(expected)
    actual_normalized = normalize_number(actual)

    return expected_normalized in actual_normalized


def evaluate_fields(invoice, ocr_text):

    results = {}

    results["supplier"] = check_text_match(
        invoice["issuer"],
        ocr_text
    )

    results["invoice_number"] = check_text_match(
        invoice["number"],
        ocr_text
    )

    results["total_amount"] = check_number_match(
        invoice["total"],
        ocr_text
    )

    return results


# ============================================================
# PREPROCESSING METHODS
# ============================================================

METHODS = {
    "Original RGB": lambda image: image,

    "Deskewing": lambda image: deskew_image(image),

    "Adaptive Thresholding": lambda image: adaptive_threshold(image),

    "Deskewing + Adaptive Thresholding": (
        lambda image: adaptive_threshold(
            deskew_image(image)
        )
    )
}


# ============================================================
# RUN EXPERIMENT
# ============================================================

def main():

    invoices = load_invoices()

    summary = {}

    print("=" * 75)
    print("OCR IMAGE PREPROCESSING EXPERIMENT")
    print("=" * 75)

    for method_name, preprocess in METHODS.items():

        print("\n" + "=" * 75)
        print(f"METHOD: {method_name}")
        print("=" * 75)

        field_results = {
            "supplier": [],
            "invoice_number": [],
            "total_amount": []
        }

        total_ocr_time = 0
        successful_invoices = 0

        for invoice in invoices:

            pdf_path = PDF_FOLDER / invoice["file"]

            if not pdf_path.exists():
                print(f"PDF NOT FOUND: {invoice['file']}")
                continue

            images = render_pdf(pdf_path)

            page_texts = []

            start_time = time.perf_counter()

            for image in images:

                processed_image = preprocess(image)

                page_text = run_ocr(processed_image)

                page_texts.append(page_text)

            elapsed = time.perf_counter() - start_time

            total_ocr_time += elapsed

            ocr_text = "\n".join(page_texts)

            results = evaluate_fields(
                invoice,
                ocr_text
            )

            successful_invoices += 1

            for field, matched in results.items():
                field_results[field].append(matched)

        if successful_invoices == 0:
            continue

        supplier_accuracy = (
            sum(field_results["supplier"])
            / successful_invoices
        ) * 100

        number_accuracy = (
            sum(field_results["invoice_number"])
            / successful_invoices
        ) * 100

        total_accuracy = (
            sum(field_results["total_amount"])
            / successful_invoices
        ) * 100

        overall_accuracy = (
            supplier_accuracy
            + number_accuracy
            + total_accuracy
        ) / 3

        average_time = total_ocr_time / successful_invoices

        summary[method_name] = {
            "supplier": supplier_accuracy,
            "invoice_number": number_accuracy,
            "total_amount": total_accuracy,
            "overall": overall_accuracy,
            "average_time": average_time
        }

        print(f"Invoices evaluated: {successful_invoices}")
        print(f"Supplier accuracy: {supplier_accuracy:.2f}%")
        print(f"Invoice number accuracy: {number_accuracy:.2f}%")
        print(f"Total amount accuracy: {total_accuracy:.2f}%")
        print(f"Overall field accuracy: {overall_accuracy:.2f}%")
        print(f"Average OCR time: {average_time:.2f}s")

    # ========================================================
    # FINAL COMPARISON
    # ========================================================

    print("\n" + "=" * 75)
    print("FINAL COMPARISON")
    print("=" * 75)

    print(
        f"{'Method':<40}"
        f"{'Supplier':>10}"
        f"{'Number':>10}"
        f"{'Total':>10}"
        f"{'Overall':>10}"
    )

    for method, result in summary.items():

        print(
            f"{method:<40}"
            f"{result['supplier']:>9.1f}%"
            f"{result['invoice_number']:>9.1f}%"
            f"{result['total_amount']:>9.1f}%"
            f"{result['overall']:>9.1f}%"
        )


if __name__ == "__main__":
    main()
