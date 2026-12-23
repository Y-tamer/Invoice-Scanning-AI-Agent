import sys
import json
import time
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timezone

from deepeval.metrics import HallucinationMetric
from deepeval.test_case import LLMTestCase

# Add the api directory to Python's import path
API_DIR = Path(__file__).resolve().parent.parent / "api"
sys.path.insert(0, str(API_DIR))

from app.services.invoice_extractor import extract_invoice_data_with_usage
from evals.judge import judge_model
from evals.evaluation_metrics import (
    calculate_cost,
    field_values_match,
    normalize_field,
    summarize_latency,
)


# Gemini 3.5 Flash-Lite standard paid pricing (USD per 1M tokens)
INPUT_TOKEN_PRICE = 0.30
OUTPUT_TOKEN_PRICE = 2.50

# Retry settings
MAX_RETRIES = 4
INITIAL_RETRY_DELAY = 5


def run_with_retry(function, task_name):
    """
    Run a function and retry temporary Gemini errors.

    Waits 5, 10, 20, and 40 seconds between retries.
    """

    for attempt in range(MAX_RETRIES + 1):
        try:
            return function()

        except Exception as e:
            error_message = str(e).upper()

            temporary_error = any(
                error in error_message
                for error in ["429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE"]
            )

            # Do not retry permanent errors
            if not temporary_error:
                raise

            # Stop after the maximum number of retries
            if attempt == MAX_RETRIES:
                raise

            delay = INITIAL_RETRY_DELAY * (2 ** attempt)

            print(
                f"{task_name} temporarily failed. "
                f"Retrying in {delay} seconds "
                f"({attempt + 1}/{MAX_RETRIES})..."
            )

            time.sleep(delay)


# Load prepared digital invoices
dataset_path = Path(__file__).parent / "digital_invoices.json"

with open(dataset_path, "r", encoding="utf-8") as file:
    invoices = [
        json.loads(line)
        for line in file
        if line.strip()
    ]


# Select the first 100 invoices
test_invoices = invoices[:25]

correct = 0
total_fields = 0

# Accuracy results for each field
field_results = {
    "supplier_name": {"correct": 0, "total": 0},
    "invoice_number": {"correct": 0, "total": 0},
    "invoice_date": {"correct": 0, "total": 0},
    "currency": {"correct": 0, "total": 0},
    "total_amount": {"correct": 0, "total": 0},
}

# Performance and token tracking
total_latency = 0
successful_extractions = 0
extraction_failed = 0
extraction_latencies = []

total_input_tokens = 0
total_output_tokens = 0
total_tokens = 0

# Hallucination evaluation
hallucination_scores = []
hallucination_passed = 0
hallucination_failed = 0
hallucination_evaluation_errors = 0

hallucination_metric = HallucinationMetric(
    threshold=0.5,
    model=judge_model,
    include_reason=True
)


# Evaluate each invoice
for index, invoice in enumerate(test_invoices, start=1):

    print(f"\nEvaluating invoice {index}/{len(test_invoices)}")

    try:
        # Measure extraction latency, including retry delays
        start_time = time.perf_counter()

        response = run_with_retry(
            lambda: extract_invoice_data_with_usage(invoice["text"]),
            "Extraction"
        )

        latency = time.perf_counter() - start_time
        extraction_latencies.append(latency)

        total_latency += latency
        successful_extractions += 1

        result = response["result"]

        # Collect token usage
        input_tokens = response["input_tokens"]
        output_tokens = response["output_tokens"]
        invoice_tokens = response["total_tokens"]

        total_input_tokens += input_tokens
        total_output_tokens += output_tokens
        total_tokens += invoice_tokens

        # Compare extracted fields with expected values
        comparisons = {
            "supplier_name": (invoice["issuer"], result.supplier_name),
            "invoice_number": (invoice["number"], result.invoice_number),
            "invoice_date": (invoice["date"], result.invoice_date),
            "currency": (invoice["currency"], result.currency),
            "total_amount": (invoice["total"], result.total_amount),
        }

        for field, (expected, actual) in comparisons.items():

            # Normalize date
            if field == "invoice_date":
                expected = datetime.fromtimestamp(
                    int(expected) / 1000,
                    tz=timezone.utc
                ).date()

            # Normalize numeric values
            elif field == "total_amount":
                expected = Decimal(str(expected))
                actual = Decimal(str(actual))

            passed = field_values_match(field, expected, actual)

            field_results[field]["total"] += 1
            total_fields += 1

            if passed:
                field_results[field]["correct"] += 1
                correct += 1

        # Evaluate hallucinations using the original invoice as context
        try:
            test_case = LLMTestCase(
                input="Extract the invoice information from this document.",
                actual_output=result.model_dump_json(),
                context=[invoice["text"]]
            )

            run_with_retry(
                lambda: hallucination_metric.measure(test_case),
                "Hallucination evaluation"
            )

            score = hallucination_metric.score
            hallucination_scores.append(score)

            if hallucination_metric.is_successful():
                hallucination_passed += 1
            else:
                hallucination_failed += 1

        except Exception as e:
            hallucination_evaluation_errors += 1
            print(f"Hallucination evaluation failed after retries: {e}")

    except Exception as e:
        extraction_failed += 1
        print(f"Extraction failed after retries: {e}")


# Calculate accuracy
accuracy = (correct / total_fields * 100) if total_fields else 0

# Calculate average latency
average_latency = (
    total_latency / successful_extractions
    if successful_extractions else 0
)
latency_summary = summarize_latency(extraction_latencies)

# Calculate extraction success rate
extraction_success_rate = (
    successful_extractions / len(test_invoices) * 100
    if test_invoices else 0
)

# Calculate estimated extraction cost
cost_summary = calculate_cost(
    total_input_tokens,
    total_output_tokens,
    INPUT_TOKEN_PRICE,
    OUTPUT_TOKEN_PRICE,
)
estimated_cost = cost_summary["total_cost_usd"]

# Calculate average hallucination support score
average_hallucination_score = (
    sum(hallucination_scores) / len(hallucination_scores)
    if hallucination_scores else 0
)


# Display results
print("\n========== EVALUATION RESULTS ==========")

print("\n--- Extraction Accuracy ---")

for field, counts in field_results.items():
    field_accuracy = (
        counts["correct"] / counts["total"] * 100
        if counts["total"] else 0
    )

    print(
        f"{field}: {field_accuracy:.2f}% "
        f"({counts['correct']}/{counts['total']})"
    )

print("----------------------------------------")
print(f"Overall Accuracy: {accuracy:.2f}%")
print(f"Total Correct Fields: {correct}/{total_fields}")
print("Note: Accuracy is calculated only from successful extractions.")

print("\n--- Extraction Reliability ---")
print(f"Successful Extractions: {successful_extractions}/{len(test_invoices)}")
print(f"Extraction Failures: {extraction_failed}")
print(f"Extraction Success Rate: {extraction_success_rate:.2f}%")

print("\n--- Latency ---")
print(f"Total Extraction Time: {total_latency:.2f} seconds")
print(f"Average Latency: {average_latency:.2f} seconds")
print(f"P50 Latency: {latency_summary['p50_seconds']:.2f} seconds")
print(f"P95 Latency: {latency_summary['p95_seconds']:.2f} seconds")

print("\n--- Token Usage ---")
print(f"Input Tokens: {total_input_tokens}")
print(f"Output Tokens: {total_output_tokens}")
print(f"Total Tokens: {total_tokens}")

print("\n--- Estimated Extraction Cost ---")
print(f"Estimated Cost: ${estimated_cost:.6f}")

print("\n--- Hallucination Evaluation ---")
print(f"Successfully Evaluated: {len(hallucination_scores)}")
print(f"Average Support Score: {average_hallucination_score:.2f}")
print(f"Passed: {hallucination_passed}")
print(f"Failed: {hallucination_failed}")
print(f"Evaluation Errors: {hallucination_evaluation_errors}")

print("\n========================================")