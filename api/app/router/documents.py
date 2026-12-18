
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import User
from app.dependencies import get_current_user
from app.schemas.schemas import DocumentResponse
from app.services import document_service

from app.workflows.invoice_graph import run_invoice_graph


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


# CREATE: Upload and process a document
@router.post("/", response_model=DocumentResponse, status_code=201)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        # 1. Save the uploaded document
        document = document_service.create_document(
            db=db,
            file=file,
            user_id=current_user.id
        )

        # 2. Update document status
        document_service.update_document(
            db=db,
            document=document,
            status="processing"
        )

        # 3. Run the LangGraph workflow
        run_invoice_graph(
            document_id=document.id,
            user_id=current_user.id,
            db=db
        )

        # 4. Refresh document to get its final status
        db.refresh(document)

        return document

    except ValueError as e:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception:
        db.rollback()

        # Try to mark the document as failed
        if "document" in locals():
            try:
                document = document_service.get_document(
                    db=db,
                    document_id=document.id,
                    user_id=current_user.id
                )

                if document is not None:
                    document_service.update_document(
                        db=db,
                        document=document,
                        status="failed"
                    )
            except Exception:
                db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Document uploaded but processing failed"
        )


# READ: Retrieve all documents belonging to the current user
@router.get("/", response_model=list[DocumentResponse])
def get_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return document_service.get_documents(db, current_user.id)


# READ: Retrieve one document belonging to the current user
@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = document_service.get_document(
        db, document_id, current_user.id
    )

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    return document


# UPDATE: Update document status
@router.patch("/{document_id}", response_model=DocumentResponse)
def update_document(
    document_id: int,
    status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = document_service.get_document(
        db, document_id, current_user.id
    )

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        return document_service.update_document(db, document, status)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# DELETE: Delete a document
@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = document_service.get_document(
        db, document_id, current_user.id
    )

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        document_service.delete_document(db, document)

        return {"message": "Document deleted successfully"}

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to delete document"
        )

