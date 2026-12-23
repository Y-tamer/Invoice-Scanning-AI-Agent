from decimal import Decimal
import pytest

from evals.evaluation_metrics import (
    calculate_cost,
    calculate_field_accuracy,
    normalize_currency,
    supplier_names_match,
    summarize_latency,
)


def test_field_accuracy_normalizes_dates_amounts_and_text():
    comparisons = [
        ("supplier_name", "  Nile Office Supplies  ", "nile office supplies"),
        ("invoice_date", 1767139200000, "2025-12-31"),
        ("total_amount", "1,140.00", Decimal("1140.00")),
        ("currency", "egp", "EGP"),
        ("invoice_number", "INV-001", "INV-002"),
        ("due_date", None, "2026-12-15"),
    ]

    result = calculate_field_accuracy(comparisons)

    assert result["correct"] == 4
    assert result["evaluated"] == 5
    assert result["accuracy_percent"] == 80.0
    assert result["fields"]["invoice_number"]["accuracy_percent"] == 0.0


def test_latency_summary_reports_mean_and_percentiles():
    result = summarize_latency([1.0, 2.0, 3.0, 10.0])

    assert result["count"] == 4
    assert result["mean_seconds"] == 4.0
    assert result["p50_seconds"] == 2.5
    assert result["p95_seconds"] == pytest.approx(8.95)
    assert result["min_seconds"] == 1.0
    assert result["max_seconds"] == 10.0


def test_cost_calculation_uses_input_and_output_pricing():
    result = calculate_cost(
        input_tokens=1_000_000,
        output_tokens=500_000,
        input_price_per_million=0.30,
        output_price_per_million=2.50,
    )

    assert result["total_tokens"] == 1_500_000
    assert result["input_cost_usd"] == 0.30
    assert result["output_cost_usd"] == 1.25
    assert result["total_cost_usd"] == 1.55


def test_currency_aliases_are_semantically_normalized():
    assert normalize_currency("$") == "usd"
    assert normalize_currency("US Dollar") == "usd"
    assert normalize_currency("EUR") == "eur"
    assert normalize_currency("€") == "eur"


def test_supplier_names_use_normalization_and_similarity():
    assert supplier_names_match(
        "Nile Office Supplies LLC",
        "Nile Office Supplies",
    )
    assert supplier_names_match(
        "Tanaka Kōbō K.K.",
        "Tanaka KMbml K.K.",
        threshold=0.75,
    )
