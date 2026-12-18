
from decimal import Decimal

from app.schemas.schemas import InvoiceExtraction


def validate_invoice(invoice: InvoiceExtraction) -> dict:

    errors = []

    # 1. Check required fields
    required_fields = {
        "invoice_number": invoice.invoice_number,
        "supplier_name": invoice.supplier_name,
        "invoice_date": invoice.invoice_date,
        "total_amount": invoice.total_amount,
    }

    for field, value in required_fields.items():
        if value is None or (isinstance(value, str) and not value.strip()):
            errors.append(f"Missing required field: {field}")

    # 2. Check date consistency
    if invoice.invoice_date and invoice.due_date:
        if invoice.due_date < invoice.invoice_date:
            errors.append("Due date cannot be earlier than invoice date")

    # 3. Check monetary values are not negative
    monetary_fields = {
        "subtotal": invoice.subtotal,
        "tax_amount": invoice.tax_amount,
        "total_amount": invoice.total_amount,
    }

    for field, value in monetary_fields.items():
        if value is not None and value < Decimal("0"):
            errors.append(f"{field} cannot be negative")

    # 4. Check invoice total calculation
    if (
        invoice.subtotal is not None
        and invoice.tax_amount is not None
        and invoice.total_amount is not None
    ):
        calculated_total = invoice.subtotal + invoice.tax_amount

        if abs(calculated_total - invoice.total_amount) > Decimal("0.01"):
            errors.append(
                "Invoice total does not equal subtotal plus tax amount"
            )

    return {
        "is_valid": len(errors) == 0,
        "errors": errors
    }
