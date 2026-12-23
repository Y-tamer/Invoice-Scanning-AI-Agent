from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from statistics import mean
import re
import unicodedata


DEFAULT_INPUT_PRICE_PER_MILLION = 0.30
DEFAULT_OUTPUT_PRICE_PER_MILLION = 2.50


def normalize_text(value):
    if value is None:
        return None
    return " ".join(str(value).strip().casefold().split())


def normalize_supplier_name(value):
    if value is None:
        return None

    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.casefold()
    text = re.sub(r"[^\w]+", " ", text)
    text = " ".join(text.split())

    suffixes = (
        r"\b(?:llc|ltd|limited|inc|incorporated|corp|corporation|co|company)\b",
        r"\b(?:sarl|sas|gmbh|ag|pte|pt|oy|kk|k k)\b",
    )
    for suffix in suffixes:
        text = re.sub(suffix, "", text)
    return " ".join(text.split())


CURRENCY_ALIASES = {
    "usd": {"usd", "us$", "$", "dollar", "dollars", "us dollar", "us dollars"},
    "eur": {"eur", "€", "euro", "euros"},
    "gbp": {"gbp", "£", "pound", "pounds", "british pound", "british pounds"},
    "aed": {"aed", "dh", "dhs", "dirham", "dirhams", "uae dirham"},
    "egp": {"egp", "e£", "egp", "le", "egyptian pound", "egyptian pounds"},
    "jpy": {"jpy", "¥", "yen", "japanese yen"},
    "cny": {"cny", "rmb", "cn¥", "yuan", "renminbi"},
    "aud": {"aud", "a$", "australian dollar", "australian dollars"},
    "nzd": {"nzd", "nz$", "new zealand dollar", "new zealand dollars"},
    "cad": {"cad", "c$", "canadian dollar", "canadian dollars"},
    "chf": {"chf", "sfr", "swiss franc", "swiss francs"},
    "inr": {"inr", "₹", "rupee", "rupees", "indian rupee"},
    "idr": {"idr", "rp", "rupiah", "indonesian rupiah"},
}


def normalize_currency(value):
    if value is None:
        return None

    text = unicodedata.normalize("NFKC", str(value)).strip().casefold()
    text = " ".join(text.split())
    for iso_code, aliases in CURRENCY_ALIASES.items():
        if text in aliases:
            return iso_code
    return text.upper()


def supplier_names_match(expected, actual, threshold=0.88):
    normalized_expected = normalize_supplier_name(expected)
    normalized_actual = normalize_supplier_name(actual)
    if normalized_expected is None or normalized_actual is None:
        return False
    if normalized_expected == normalized_actual:
        return True

    similarity = SequenceMatcher(
        None,
        normalized_expected,
        normalized_actual,
    ).ratio()
    return similarity >= threshold


def field_values_match(field_name, expected, actual):
    if field_name in {"supplier_name"}:
        return supplier_names_match(expected, actual)
    if field_name == "currency":
        return normalize_currency(expected) == normalize_currency(actual)
    return normalize_field(field_name, expected) == normalize_field(field_name, actual)


def normalize_decimal(value):
    if value is None:
        return None

    try:
        normalized = str(value).replace(",", "").strip()
        return Decimal(normalized)
    except (InvalidOperation, TypeError, ValueError):
        return None


def normalize_date(value):
    if value is None:
        return None

    try:
        if isinstance(value, (int, float)) or str(value).strip().isdigit():
            timestamp = float(value)
            if timestamp > 10_000_000_000:
                timestamp /= 1000
            return datetime.fromtimestamp(timestamp, tz=timezone.utc).date()
        return date.fromisoformat(str(value).strip()[:10])
    except (ValueError, TypeError, OverflowError):
        return None


def normalize_field(field_name, value):
    if field_name in {"invoice_date", "due_date", "date"}:
        return normalize_date(value)
    if field_name in {"subtotal", "tax_amount", "tax", "total_amount", "total"}:
        return normalize_decimal(value)
    if field_name == "currency":
        return normalize_text(value).upper() if normalize_text(value) else None
    return normalize_text(value)


def calculate_field_accuracy(comparisons):
    """
    Calculate accuracy from (field, expected, actual) comparisons.

    Returns field-level counts and overall field accuracy.
    """
    field_results = {}
    exact_field_results = {}
    correct = 0
    exact_correct = 0
    evaluated = 0

    for field_name, expected, actual in comparisons:
        normalized_expected = normalize_field(field_name, expected)
        normalized_actual = normalize_field(field_name, actual)

        if normalized_expected is None:
            continue

        counts = field_results.setdefault(field_name, {"correct": 0, "evaluated": 0})
        exact_counts = exact_field_results.setdefault(
            field_name,
            {"correct": 0, "evaluated": 0},
        )
        counts["evaluated"] += 1
        exact_counts["evaluated"] += 1
        evaluated += 1

        exact_match = normalized_expected == normalized_actual
        semantic_match = field_values_match(field_name, expected, actual)

        if exact_match:
            exact_correct += 1
            exact_counts["correct"] += 1
        if semantic_match:
            counts["correct"] += 1
            correct += 1

    result = {}
    for field_name, counts in field_results.items():
        result[field_name] = {
            **counts,
            "accuracy_percent": (
                counts["correct"] / counts["evaluated"] * 100
                if counts["evaluated"] else 0.0
            ),
            "exact_match": {
                "correct": exact_field_results[field_name]["correct"],
                "evaluated": exact_field_results[field_name]["evaluated"],
                "accuracy_percent": (
                    exact_field_results[field_name]["correct"]
                    / exact_field_results[field_name]["evaluated"]
                    * 100
                    if exact_field_results[field_name]["evaluated"] else 0.0
                ),
            },
        }

    return {
        "fields": result,
        "correct": correct,
        "exact_correct": exact_correct,
        "evaluated": evaluated,
        "accuracy_percent": correct / evaluated * 100 if evaluated else 0.0,
        "exact_accuracy_percent": exact_correct / evaluated * 100 if evaluated else 0.0,
    }


def percentile(values, percentile_value):
    if not values:
        return 0.0

    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile_value
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower

    if lower == upper:
        return float(ordered[lower])
    return float(ordered[lower] + (ordered[upper] - ordered[lower]) * fraction)


def summarize_latency(latencies_seconds):
    latencies = [float(value) for value in latencies_seconds if value is not None]

    if not latencies:
        return {
            "count": 0,
            "mean_seconds": 0.0,
            "p50_seconds": 0.0,
            "p95_seconds": 0.0,
            "min_seconds": 0.0,
            "max_seconds": 0.0,
        }

    return {
        "count": len(latencies),
        "mean_seconds": mean(latencies),
        "p50_seconds": percentile(latencies, 0.50),
        "p95_seconds": percentile(latencies, 0.95),
        "min_seconds": min(latencies),
        "max_seconds": max(latencies),
    }


def calculate_cost(
    input_tokens,
    output_tokens,
    input_price_per_million=DEFAULT_INPUT_PRICE_PER_MILLION,
    output_price_per_million=DEFAULT_OUTPUT_PRICE_PER_MILLION,
):
    input_tokens = max(0, int(input_tokens or 0))
    output_tokens = max(0, int(output_tokens or 0))
    input_cost = input_tokens / 1_000_000 * input_price_per_million
    output_cost = output_tokens / 1_000_000 * output_price_per_million

    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "input_cost_usd": input_cost,
        "output_cost_usd": output_cost,
        "total_cost_usd": input_cost + output_cost,
    }
