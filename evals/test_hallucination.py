
import sys
import traceback
from pathlib import Path

API_DIR = Path(__file__).resolve().parent.parent / "api"
sys.path.insert(0, str(API_DIR))

from deepeval.metrics import HallucinationMetric
from deepeval.test_case import LLMTestCase

from evals.judge import judge_model
from app.services.invoice_extractor import extract_invoice_data


# Load one invoice from the digital dataset
dataset_path = Path(__file__).parent / "digital_invoices.json"

with open(dataset_path, "r", encoding="utf-8") as file:
    invoice = __import__("json").loads(next(file))

# Extract invoice information
result = extract_invoice_data(invoice["text"])

# Prepare test case
test_case = LLMTestCase(
    input="Extract the invoice information from this document.",
    actual_output=result.model_dump_json(),
    context=[invoice["text"]]
)

# Create hallucination metric
metric = HallucinationMetric(
    threshold=0.5,
    model=judge_model,
    include_reason=True,
    async_mode=False,
    verbose_mode=True
)

# Run evaluation
try:
    metric.measure(test_case)

    print("\n========== HALLUCINATION TEST ==========")
    print("Score:", metric.score)
    print("Reason:", metric.reason)
    print("Passed:", metric.is_successful())
    print("========================================")

except Exception:
    print("\nHallucination evaluation encountered an error:")
    traceback.print_exc()
