
from app.workflows.invoice_graph import check_validation
from app.workflows.invoice_graph import retry_extraction
def test_valid_invoice_goes_to_save():

    state = {
        "validation_result": {
            "is_valid": True,
            "errors": []
        },
        "retry_count": 0
    }

    result = check_validation(state)

    assert result == "save_invoice"


def test_invalid_invoice_goes_to_retry():

    state = {
        "validation_result": {
            "is_valid": False,
            "errors": ["Missing required field: invoice_number"]
        },
        "retry_count": 0
    }

    result = check_validation(state)

    assert result == "retry_extraction"


def test_invalid_invoice_after_retry_goes_to_review():

    state = {
        "validation_result": {
            "is_valid": False,
            "errors": ["Missing required field: invoice_number"]
        },
        "retry_count": 1
    }

    result = check_validation(state)

    assert result == "create_review"

from unittest.mock import patch
from app.schemas.schemas import InvoiceExtraction


def test_retry_extraction_increments_retry_count():

    fake_invoice = InvoiceExtraction(
        invoice_number="INV-001",
        supplier_name="Nile Office Supplies",
        invoice_date="2026-12-01",
        currency="EGP",
        subtotal="1000.00",
        tax_amount="140.00",
        total_amount="1140.00"
    )

    state = {
        "invoice_text": "Sample invoice text",
        "retry_count": 0,
        "validation_result": {
            "is_valid": False,
            "errors": ["Missing required field: invoice_number"]
        }
    }

    with patch(
        "app.workflows.invoice_graph.extract_invoice_data",
        return_value=fake_invoice
    ) as mock_extractor:

        result = retry_extraction(state)

    assert result["retry_count"] == 1
    assert result["invoice_data"]["invoice_number"] == "INV-001"

    mock_extractor.assert_called_once()


def test_retry_successfully_leads_to_approval():

    # Simulate a valid invoice after retry
    state = {
        "validation_result": {
            "is_valid": True,
            "errors": []
        },
        "retry_count": 1
    }

    result = check_validation(state)

    assert result == "save_invoice"


def test_retry_failure_leads_to_human_review():

    # Simulate an invoice that is still invalid after retry
    state = {
        "validation_result": {
            "is_valid": False,
            "errors": ["Missing required field: invoice_number"]
        },
        "retry_count": 1
    }

    result = check_validation(state)

    assert result == "create_review"
