
from sqlalchemy.orm import Session

from app.database.models import Invoice, Document


# CREATE
def create_invoice(db: Session, invoice_data: dict, user_id: int):

    document = db.query(Document).filter(
        Document.id == invoice_data["document_id"],
        Document.user_id == user_id
    ).first()

    if document is None:
        raise ValueError("Document not found")

    existing_invoice = db.query(Invoice).filter(
        Invoice.document_id == document.id
    ).first()

    if existing_invoice:
        raise ValueError("Invoice already exists for this document")

    new_invoice = Invoice(**invoice_data)

    db.add(new_invoice)
    db.commit()
    db.refresh(new_invoice)

    return new_invoice


# READ ALL
def get_invoices(db: Session, user_id: int):

    return (
        db.query(Invoice)
        .join(Document)
        .filter(Document.user_id == user_id)
        .all()
    )


# READ ONE
def get_invoice(db: Session, invoice_id: int, user_id: int):

    return (
        db.query(Invoice)
        .join(Document)
        .filter(
            Invoice.id == invoice_id,
            Document.user_id == user_id
        )
        .first()
    )


# UPDATE
def update_invoice(db: Session, invoice: Invoice, update_data: dict):

    for key, value in update_data.items():
        setattr(invoice, key, value)

    db.commit()
    db.refresh(invoice)

    return invoice


# DELETE
def delete_invoice(db: Session, invoice: Invoice):

    db.delete(invoice)
    db.commit()


