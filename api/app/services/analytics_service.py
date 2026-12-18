from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.models import Invoice, Document


def get_invoice_analytics(db: Session, user_id: int):

    # Base query: only approved invoices belonging to this user
    base_query = (
        db.query(Invoice)
        .join(Document, Invoice.document_id == Document.id)
        .filter(
            Document.user_id == user_id,
            Document.status == "approved"
        )
    )

    # 1. Total number of approved invoices
    total_invoices = base_query.count()

    # 2. Total invoice value grouped by currency
    currency_totals = (
        db.query(
            Invoice.currency,
            func.sum(Invoice.total_amount).label("total_amount")
        )
        .join(Document, Invoice.document_id == Document.id)
        .filter(
            Document.user_id == user_id,
            Document.status == "approved"
        )
        .group_by(Invoice.currency)
        .all()
    )

    # 3. Monthly spending grouped by month and currency
    # 3. Monthly spending grouped by month and currency
    month_expression = func.date_trunc(
        "month",
        Invoice.invoice_date
    )

    monthly_totals = (
        db.query(
            month_expression.label("month"),
            Invoice.currency,
            func.sum(Invoice.total_amount).label("total_amount")
        )
        .join(Document, Invoice.document_id == Document.id)
        .filter(
            Document.user_id == user_id,
            Document.status == "approved",
            Invoice.invoice_date.isnot(None)
        )
        .group_by(
            month_expression,
            Invoice.currency
        )
        .order_by(month_expression)
        .all()
    )
    return {
        "total_invoices": total_invoices,

        "currency_totals": [
            {
                "currency": currency or "Unknown",
                "total_amount": str(total_amount or 0)
            }
            for currency, total_amount in currency_totals
        ],

        "monthly_totals": [
            {
                "month": month.strftime("%Y-%m"),
                "currency": currency or "Unknown",
                "total_amount": str(total_amount or 0)
            }
            for month, currency, total_amount in monthly_totals
        ]
    }