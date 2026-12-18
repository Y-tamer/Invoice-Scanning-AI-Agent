
import json
import io
import re
import time
from pathlib import Path

import pymupdf
import pytesseract

from PIL import Image


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_PATH = PROJECT_ROOT / "evals" / "scanned_invoices.json"
PDF_FOLDER = PROJECT_ROOT / "data" / "scanned_pdfs"

NUMBER_OF_INVOICES = 10

DPI_SCALES = [1.5, 2.0, 2.5, 3.0]

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

OCR_LANGUAGE = "eng"
PSM_MODE = 6


# ============================================================
# LOAD DATASET
# ============================================================

def load_invoices():

    invoices = []

    with open(DATASET_PATH, "r", encoding="utf-8") as file:

        for line in file:

            if line.strip():
                invoices.append(json.loads(line))

            if len(invoices) == NUMBER_OF_INVOICES:
                break

    return invoices


# ============================================================
# RENDER PDF PAGES
# ============================================================

def render_pdf_pages(pdf_path, dpi_scale):

    images = []

    start_time = time.perf_counter()

    with pymupdf.open(pdf_path) as pdf:

        for page in pdf:

            matrix = pymupdf.Matrix(
                dpi_scale,
                dpi_scale
            )

            pixmap = page.get_pixmap(
                matrix=matrix,
                alpha=False
            )

            image = Image.open(
                io.BytesIO(pixmap.tobytes("png"))
            ).copy()

            images.append(image)

    render_latency = time.perf_counter() - start_time

    return images, render_latency


# ============================================================
# OCR
# ============================================================

def run_ocr(images, psm):

    extracted_pages = []

    start_time = time.perf_counter()

    for image in images:

        text = pytesseract.image_to_string(
            image,
            lang=OCR_LANGUAGE,
            config=f"--psm {psm}"
        )

        extracted_pages.append(text)

    ocr_latency = time.perf_counter() - start_time

    return "\n".join(extracted_pages), ocr_latency


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


# ============================================================
# FIELD MATCHING
# ============================================================

def check_field(expected, extracted_text):

    if expected is None or str(expected).strip() == "":
        return None

    expected_normalized = normalize_text(expected)
    extracted_normalized = normalize_text(extracted_text)

    if not expected_normalized:
        return None

    return expected_normalized in extracted_normalized


def evaluate_fields(invoice, extracted_text):

    fields = {
        "supplier": invoice.get("issuer"),
        "invoice_number": invoice.get("number"),
        "currency": invoice.get("currency"),
        "total_amount": invoice.get("total")
    }

    return {
        field: check_field(expected, extracted_text)
        for field, expected in fields.items()
    }


# ============================================================
# MAIN EXPERIMENT
# ============================================================

def main():

    print("=" * 65)
    print("DPI OCR EXPERIMENT")
    print("=" * 65)

    print(f"\nDPI scales: {DPI_SCALES}")
    print(f"Fixed PSM mode: {PSM_MODE}")

    invoices = load_invoices()

    print(f"Selected invoices: {len(invoices)}")

    results = {
        dpi: {
            "render_latencies": [],
            "ocr_latencies": [],
            "characters": [],
            "field_matches": {
                "supplier": 0,
                "invoice_number": 0,
                "currency": 0,
                "total_amount": 0
            },
            "field_evaluations": {
                "supplier": 0,
                "invoice_number": 0,
                "currency": 0,
                "total_amount": 0
            }
        }
        for dpi in DPI_SCALES
    }

    # ========================================================
    # PROCESS INVOICES
    # ========================================================

    for index, invoice in enumerate(invoices, start=1):

        relative_path = Path(invoice["file"])
        pdf_path = PDF_FOLDER / relative_path

        print("\n" + "=" * 65)
        print(f"INVOICE {index}/{len(invoices)}")
        print("=" * 65)

        print(f"PDF: {relative_path}")

        if not pdf_path.exists():
            print("PDF not found. Skipping.")
            continue

        # Test every DPI scale on the same invoice.
        for dpi in DPI_SCALES:

            images, render_latency = render_pdf_pages(
                pdf_path,
                dpi
            )

            extracted_text, ocr_latency = run_ocr(
                images,
                PSM_MODE
            )

            field_results = evaluate_fields(
                invoice,
                extracted_text
            )

            data = results[dpi]

            data["render_latencies"].append(render_latency)
            data["ocr_latencies"].append(ocr_latency)
            data["characters"].append(len(extracted_text))

            for field, matched in field_results.items():

                if matched is not None:

                    data["field_evaluations"][field] += 1

                    if matched:
                        data["field_matches"][field] += 1

            print(f"\n--- DPI {dpi} ---")

            print(f"Rendering time: {render_latency:.2f}s")
            print(f"OCR time: {ocr_latency:.2f}s")
            print(f"Extracted characters: {len(extracted_text)}")

            for field, matched in field_results.items():

                print(f"{field}: {matched}")

            # Release images before testing the next DPI.
            for image in images:
                image.close()

    # ========================================================
    # FINAL RESULTS
    # ========================================================

    print("\n" + "=" * 65)
    print("FINAL DPI COMPARISON")
    print("=" * 65)

    for dpi in DPI_SCALES:

        data = results[dpi]

        if not data["ocr_latencies"]:
            continue

        count = len(data["ocr_latencies"])

        average_render = (
            sum(data["render_latencies"]) / count
        )

        average_ocr = (
            sum(data["ocr_latencies"]) / count
        )

        average_total = average_render + average_ocr

        average_characters = (
            sum(data["characters"]) / count
        )

        print(f"\nDPI {dpi}")

        print(f"Average rendering time: {average_render:.2f}s")
        print(f"Average OCR time: {average_ocr:.2f}s")
        print(f"Average combined time: {average_total:.2f}s")
        print(f"Average characters: {average_characters:.0f}")

        for field in data["field_matches"]:

            matches = data["field_matches"][field]
            evaluated = data["field_evaluations"][field]

            if evaluated:

                accuracy = matches / evaluated * 100

                print(
                    f"{field}: {accuracy:.2f}% "
                    f"({matches}/{evaluated})"
                )

    print("\n" + "=" * 65)
    print("DPI EXPERIMENT COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    main()
