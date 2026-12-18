
from datetime import date
from decimal import Decimal

from app.schemas.schemas import InvoiceExtraction
from app.services.validation_service import validate_invoice


def create_valid_invoice():
    """Create a valid invoice for testing."""

    return InvoiceExtraction(
        invoice_number="INV-001",
        supplier_name="Nile Office Supplies",
        invoice_date=date(2026, 12, 1),
        due_date=date(2026, 12, 15),
        currency="EGP",
        subtotal=Decimal("1000.00"),
        tax_amount=Decimal("140.00"),
        total_amount=Decimal("1140.00"),
    )


def test_valid_invoice():

    invoice = create_valid_invoice()

    result = validate_invoice(invoice)

    assert result["is_valid"] is True
    assert result["errors"] == []


def test_missing_required_field():

    invoice = create_valid_invoice()
    invoice.invoice_number = None

    result = validate_invoice(invoice)

    assert result["is_valid"] is False
    assert "Missing required field: invoice_number" in result["errors"]


def test_invalid_dates():

    invoice = create_valid_invoice()
    invoice.due_date = date(2026, 11, 30)

    result = validate_invoice(invoice)

    assert result["is_valid"] is False
    assert "Due date cannot be earlier than invoice date" in result["errors"]


def test_negative_monetary_value():

    invoice = create_valid_invoice()
    invoice.tax_amount = Decimal("-50.00")

    result = validate_invoice(invoice)

    assert result["is_valid"] is False
    assert "tax_amount cannot be negative" in result["errors"]


def test_incorrect_total_calculation():

    invoice = create_valid_invoice()
    invoice.total_amount = Decimal("1200.00")

    result = validate_invoice(invoice)

    assert result["is_valid"] is False
    assert "Invoice total does not equal subtotal plus tax amount" in result["errors"]


def test_multiple_validation_errors():

    invoice = create_valid_invoice()

    invoice.invoice_number = None
    invoice.due_date = date(2026, 11, 30)
    invoice.tax_amount = Decimal("-50.00")

    result = validate_invoice(invoice)

    assert result["is_valid"] is False
    assert len(result["errors"]) == 3
