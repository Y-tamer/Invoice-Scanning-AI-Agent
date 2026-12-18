
from decimal import Decimal


golden_dataset = [
    {
        "id": "invoice_001",
        "description": "Normal English invoice",

        "expected_output": {
            "supplier_name": "Nile Office Supplies LLC",
            "invoice_number": "INV-2026-0042",
            "currency": "EGP",
            "subtotal": Decimal("10550.00"),
            "tax": Decimal("1477.00"),
            "total": Decimal("12027.00"),
        },

        "expected_status": "approved",
    },

    {
        "id": "invoice_002",
        "description": "Invoice with missing invoice number",

        "expected_output": {
            "supplier_name": "Cairo Office Solutions",
            "invoice_number": None,
            "currency": "EGP",
            "subtotal": Decimal("5000.00"),
            "tax": Decimal("700.00"),
            "total": Decimal("5700.00"),
        },

        "expected_status": "review",
    },

    {
        "id": "invoice_003",
        "description": "Invoice with invalid dates",

        "expected_output": {
            "supplier_name": "Alexandria Supplies",
            "invoice_number": "INV-003",
            "currency": "EGP",
            "subtotal": Decimal("3000.00"),
            "tax": Decimal("420.00"),
            "total": Decimal("3420.00"),
        },

        "expected_status": "review",
    },
]
