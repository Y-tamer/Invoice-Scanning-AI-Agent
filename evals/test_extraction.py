
from decimal import Decimal, InvalidOperation
from pydantic import BaseModel

from evals.golden_dataset import golden_dataset


def normalize_value(value, expected_value):

    if isinstance(expected_value, Decimal):

        if isinstance(value, Decimal):
            return value

        try:
            return Decimal(str(value))

        except (InvalidOperation, TypeError, ValueError):
            return value

    return value


def compare_extraction(actual_output, expected_output):
    """
    Compare Gemini's extracted invoice fields
    against the expected invoice fields.
    """

    # Convert Pydantic model into a dictionary
    if isinstance(actual_output, BaseModel):
        actual_output = actual_output.model_dump()

    results = {}

    for field, expected_value in expected_output.items():

        actual_value = actual_output.get(field)

        actual_value = normalize_value(
            actual_value,
            expected_value
        )

        results[field] = {
            "expected": expected_value,
            "actual": actual_value,
            "passed": actual_value == expected_value
        }

    return results


def calculate_accuracy(results):
    """
    Calculate the percentage of correctly
    extracted fields.
    """

    total_fields = len(results)

    if total_fields == 0:
        return 0.0

    correct_fields = sum(
        1 for result in results.values()
        if result["passed"]
    )

    return (correct_fields / total_fields) * 100


def test_extraction_comparison():

    # Use the first Golden Dataset example
    test_case = golden_dataset[0]

    # Simulated output for testing the comparison logic.
    # We will replace this with actual Gemini output later.
    actual_output = {
        "supplier_name": "Nile Office Supplies LLC",
        "invoice_number": "INV-2026-0042",
        "currency": "EGP",
        "subtotal": Decimal("10550.00"),
        "tax": Decimal("1477.00"),
        "total": Decimal("12027.00"),
    }

    results = compare_extraction(
        actual_output,
        test_case["expected_output"]
    )

    accuracy = calculate_accuracy(results)

    print("\nExtraction Evaluation Results")
    print("-" * 40)

    for field, result in results.items():

        status = "PASS" if result["passed"] else "FAIL"

        print(
            f"{field}: {status} "
            f"(Expected: {result['expected']}, "
            f"Actual: {result['actual']})"
        )

    print("-" * 40)
    print(f"Extraction Accuracy: {accuracy:.2f}%")

    assert accuracy == 100.0
