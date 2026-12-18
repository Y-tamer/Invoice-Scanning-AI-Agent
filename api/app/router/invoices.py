
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import User
from app.dependencies import get_current_user

from app.schemas.schemas import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse
)

from app.services import invoice_service


router = APIRouter(
    prefix="/invoices",
    tags=["Invoices"]
)


# CREATE
@router.post("/", response_model=InvoiceResponse, status_code=201)
def create_invoice(
    invoice_data: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return invoice_service.create_invoice(
            db=db,
            invoice_data=invoice_data.model_dump(),
            user_id=current_user.id
        )
    except ValueError as e:
        message = str(e)
        status_code = 404 if message == "Document not found" else 409
        raise HTTPException(status_code=status_code, detail=message)


# READ ALL
@router.get("/", response_model=list[InvoiceResponse])
def get_invoices(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return invoice_service.get_invoices(
        db=db,
        user_id=current_user.id
    )


# READ ONE
@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    invoice = invoice_service.get_invoice(
        db=db,
        invoice_id=invoice_id,
        user_id=current_user.id
    )

    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    return invoice


# UPDATE
@router.patch("/{invoice_id}", response_model=InvoiceResponse)
def update_invoice(
    invoice_id: int,
    invoice_data: InvoiceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    invoice = invoice_service.get_invoice(
        db=db,
        invoice_id=invoice_id,
        user_id=current_user.id
    )

    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    update_data = invoice_data.model_dump(exclude_unset=True)

    return invoice_service.update_invoice(
        db=db,
        invoice=invoice,
        update_data=update_data
    )


# DELETE
@router.delete("/{invoice_id}")
def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    invoice = invoice_service.get_invoice(
        db=db,
        invoice_id=invoice_id,
        user_id=current_user.id
    )

    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    invoice_service.delete_invoice(db, invoice)

    return {"message": "Invoice deleted successfully"}
