import sys
import json
import time
import io
import unicodedata
from pathlib import Path, PurePosixPath
from datetime import datetime, date, timezone
from decimal import Decimal, InvalidOperation

import pymupdf
import pytesseract
from PIL import Image
from deepeval.metrics import HallucinationMetric
from deepeval.test_case import LLMTestCase

# Project paths and imports
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "api"))

from app.services.invoice_extractor import extract_invoice_data_with_usage
from evals.judge import judge_model
from evals.evaluation_metrics import (
    calculate_cost,
    field_values_match,
    normalize_currency,
    normalize_supplier_name,
    summarize_latency,
)

# -------------------- CONFIG --------------------

DATASET_PATH = PROJECT_DIR / "evals" / "scanned_invoices.json"
PDF_DIR = PROJECT_DIR / "data" / "scanned_pdfs"
ERROR_REPORT = PROJECT_DIR / "evals" / "scanned_error_report.json"

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

NUMBER_OF_INVOICES = 25
DPI_SCALE = 2.5
INPUT_PRICE_PER_MILLION = 0.30
OUTPUT_PRICE_PER_MILLION = 2.50

LANGUAGES = {
    "en": "eng", "fr": "fra", "de": "deu", "es": "spa",
    "it": "ita", "pt": "por", "tr": "tur", "nl": "nld",
    "pl": "pol", "ro": "ron", "ru": "rus", "ar": "ara"
}
AVAILABLE_LANGUAGES = set(pytesseract.get_languages(config=""))

# -------------------- HELPERS --------------------

def load_invoices():
    with open(DATASET_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()][:NUMBER_OF_INVOICES]


def get_ocr_language(invoice_language):
    requested = LANGUAGES.get(str(invoice_language).lower(), "eng")
    if requested in AVAILABLE_LANGUAGES:
        return requested
    if "eng" in AVAILABLE_LANGUAGES:
        return "eng"
    return next(iter(AVAILABLE_LANGUAGES))


def extract_ocr_text(pdf_path, invoice_language):
    language = get_ocr_language(invoice_language)
    pages = []

    with pymupdf.open(pdf_path) as pdf:
        for page in pdf:
            pix = page.get_pixmap(
                matrix=pymupdf.Matrix(DPI_SCALE, DPI_SCALE),
                alpha=False
            )
            image = Image.open(io.BytesIO(pix.tobytes("png")))
            pages.append(pytesseract.image_to_string(
                image, lang=language, config="--psm 6"
            ))

    return "\n".join(pages).strip()


def normalize_text(value):
    if value is None:
        return None
    value = unicodedata.normalize("NFKC", str(value))
    return " ".join(value.casefold().split())


def normalize_currency(value):
    return str(value).strip().upper() if value is not None else None


def normalize_amount(value):
    if value is None:
        return None
    try:
        return Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, ValueError):
        return None


def normalize_date(value):
    if value is None:
        return None
    try:
        if isinstance(value, (int, float)) or str(value).isdigit():
            timestamp = float(value)
            if timestamp > 10_000_000_000:
                timestamp /= 1000
            return datetime.fromtimestamp(timestamp, tz=timezone.utc).date()
        return date.fromisoformat(str(value).strip()[:10])
    except (ValueError, TypeError, OverflowError):
        return None


def compare_fields(extracted, invoice):
    pairs = {
        "supplier_name": (extracted.supplier_name, invoice.get("issuer")),
        "invoice_number": (extracted.invoice_number, invoice.get("number")),
        "invoice_date": (extracted.invoice_date, invoice.get("date")),
        "currency": (extracted.currency, invoice.get("currency")),
        "total_amount": (extracted.total_amount, invoice.get("total")),
    }
    return pairs


def evaluate_hallucination(ocr_text, extracted):
    test_case = LLMTestCase(
        input=ocr_text,
        actual_output=str(extracted.model_dump(exclude_none=True)),
        context=[ocr_text]
    )
    metric = HallucinationMetric(threshold=0.5, model=judge_model)
    metric.measure(test_case)
    return metric.score, metric.is_successful()


# -------------------- MAIN EVALUATION --------------------

def main():
    invoices = load_invoices()
    fields = ["supplier_name", "invoice_number", "invoice_date", "currency", "total_amount"]
    correct = {field: 0 for field in fields}
    evaluated = {field: 0 for field in fields}

    missing_pdfs = ocr_failures = extraction_failures = 0
    ocr_seconds = gemini_seconds = 0.0
    gemini_latencies = []
    ocr_latencies = []
    successful_ocr = successful_extractions = 0
    input_tokens = output_tokens = total_tokens = 0
    hallucination_scores = []
    hallucination_passed = hallucination_failed = hallucination_errors = 0
    error_report = []

    total_start = time.perf_counter()
    print(f"Evaluating {len(invoices)} scanned invoices")
    print(f"Tesseract languages installed: {sorted(AVAILABLE_LANGUAGES)}")

    for index, invoice in enumerate(invoices, 1):
        relative_path = invoice.get("file")
        pdf_path = PDF_DIR / Path(*PurePosixPath(relative_path).parts) if relative_path else None

        if not pdf_path or not pdf_path.exists():
            missing_pdfs += 1
            print(f"{index}: PDF missing")
            continue

        # OCR
        try:
            start = time.perf_counter()
            ocr_text = extract_ocr_text(pdf_path, invoice.get("lang", "en"))
            ocr_latency = time.perf_counter() - start
            ocr_seconds += ocr_latency
            ocr_latencies.append(ocr_latency)
            if not ocr_text:
                raise ValueError("OCR returned empty text")
            successful_ocr += 1
        except Exception as error:
            ocr_failures += 1
            print(f"{index}: OCR failed: {error}")
            continue

        # Gemini extraction
        try:
            start = time.perf_counter()
            response = extract_invoice_data_with_usage(ocr_text)
            gemini_latency = time.perf_counter() - start
            gemini_seconds += gemini_latency
            gemini_latencies.append(gemini_latency)
            extracted = response["result"]
            successful_extractions += 1

            input_tokens += response["input_tokens"]
            output_tokens += response["output_tokens"]
            total_tokens += response["total_tokens"]
        except Exception as error:
            extraction_failures += 1
            print(f"{index}: extraction failed: {error}")
            continue

        # Ground-truth accuracy and detailed error report
        comparisons = compare_fields(extracted, invoice)
        invoice_errors = {}

        for field, (actual, expected) in comparisons.items():
            if expected is None:
                continue
            evaluated[field] += 1
            if field_values_match(field, expected, actual):
                correct[field] += 1
            else:
                invoice_errors[field] = {
                    "expected": str(expected),
                    "actual": str(actual) if actual is not None else None
                }

        if invoice_errors:
            error_report.append({
                "dataset_index": invoice.get("idx"),
                "pdf": relative_path,
                "errors": invoice_errors,
                "ocr_text": ocr_text
            })

        # Hallucination support
        try:
            score, passed = evaluate_hallucination(ocr_text, extracted)
            hallucination_scores.append(score)
            if passed:
                hallucination_passed += 1
            else:
                hallucination_failed += 1
        except Exception as error:
            hallucination_errors += 1
            print(f"{index}: hallucination evaluation failed: {error}")

        print(f"{index}/{len(invoices)} completed")

    # Save mismatches with OCR text so OCR and Gemini errors can be separated.
    with open(ERROR_REPORT, "w", encoding="utf-8") as f:
        json.dump(error_report, f, ensure_ascii=False, indent=2, default=str)

    total_fields = sum(evaluated.values())
    total_correct = sum(correct.values())
    total_time = time.perf_counter() - total_start
    cost_summary = calculate_cost(
        input_tokens,
        output_tokens,
        INPUT_PRICE_PER_MILLION,
        OUTPUT_PRICE_PER_MILLION,
    )
    input_cost = cost_summary["input_cost_usd"]
    output_cost = cost_summary["output_cost_usd"]
    ocr_latency_summary = summarize_latency(ocr_latencies)
    gemini_latency_summary = summarize_latency(gemini_latencies)

    print("\n========== SCANNED EVALUATION ==========")
    print(f"Selected: {len(invoices)} | Missing PDFs: {missing_pdfs}")
    print(f"OCR success: {successful_ocr} | OCR failures: {ocr_failures}")
    print(f"Average OCR time: {ocr_seconds / successful_ocr:.2f}s" if successful_ocr else "Average OCR time: N/A")
    print(
        f"OCR P50/P95: {ocr_latency_summary['p50_seconds']:.2f}s / "
        f"{ocr_latency_summary['p95_seconds']:.2f}s"
        if successful_ocr else "OCR P50/P95: N/A"
    )
    print(f"Gemini success: {successful_extractions} | Extraction failures: {extraction_failures}")
    print(f"Average Gemini time: {gemini_seconds / successful_extractions:.2f}s" if successful_extractions else "Average Gemini time: N/A")
    print(
        f"Gemini P50/P95: {gemini_latency_summary['p50_seconds']:.2f}s / "
        f"{gemini_latency_summary['p95_seconds']:.2f}s"
        if successful_extractions else "Gemini P50/P95: N/A"
    )

    print("\nField accuracy:")
    for field in fields:
        accuracy = correct[field] / evaluated[field] * 100 if evaluated[field] else 0
        print(f"{field}: {accuracy:.2f}% ({correct[field]}/{evaluated[field]})")

    overall = total_correct / total_fields * 100 if total_fields else 0
    print(f"Overall accuracy: {overall:.2f}% ({total_correct}/{total_fields})")

    print("\nToken usage:")
    print(f"Input: {input_tokens:,} | Output: {output_tokens:,} | Total: {total_tokens:,}")
    print(f"Estimated extraction cost: ${input_cost + output_cost:.6f}")
    print("(Hallucination judge cost is not included.)")

    average_support = sum(hallucination_scores) / len(hallucination_scores) if hallucination_scores else 0
    print("\nHallucination:")
    print(f"Evaluated: {len(hallucination_scores)} | Average support: {average_support:.4f}")
    print(f"Passed: {hallucination_passed} | Failed: {hallucination_failed} | Evaluation errors: {hallucination_errors}")

    print(f"\nTotal elapsed time: {total_time:.2f}s")
    print(f"Error report saved to: {ERROR_REPORT}")


if __name__ == "__main__":
    main()
