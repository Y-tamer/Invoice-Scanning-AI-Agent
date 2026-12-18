
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.database.models import Document, Invoice, Review
from app.services import storage_service


ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}

ALLOWED_STATUSES = {
    "pending",
    "processing",
    "approved",
    "needs_review",
    "failed"
}


# CREATE: Upload and register a document
def create_document(db: Session, file: UploadFile, user_id: int):

    if not file.filename:
        raise ValueError("Filename is required")

    file_extension = Path(file.filename).suffix.lower()

    if file_extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type")

    stored_filename = f"{uuid.uuid4()}{file_extension}"
    object_key = f"uploads/{stored_filename}"

    file_content = file.file.read()
    content_type = file.content_type or "application/octet-stream"

    uploaded = False

    try:
        storage_service.upload_file(
            file_content=file_content,
            object_key=object_key,
            content_type=content_type
        )

        uploaded = True

        document = Document(
            filename=file.filename,
            file_path=object_key,
            file_type=file_extension.lstrip("."),
            status="pending",
            user_id=user_id
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return document

    except Exception:
        db.rollback()

        if uploaded:
            try:
                storage_service.delete_file(object_key)
            except Exception:
                pass

        raise


# READ: Retrieve documents belonging to one user
def get_documents(db: Session, user_id: int):
    return db.query(Document).filter(
        Document.user_id == user_id
    ).all()


# READ: Retrieve one document belonging to one user
def get_document(db: Session, document_id: int, user_id: int):
    return db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == user_id
    ).first()


# UPDATE: Update document status
def update_document(
    db: Session,
    document: Document,
    status: str
):

    if status not in ALLOWED_STATUSES:
        raise ValueError("Invalid document status")

    document.status = status

    db.commit()
    db.refresh(document)

    return document


# DELETE: Delete a document
def delete_document(db: Session, document: Document):

    object_key = document.file_path

    # Delete associated invoice and review records first
    db.query(Invoice).filter(
        Invoice.document_id == document.id
    ).delete(synchronize_session=False)

    db.query(Review).filter(
        Review.document_id == document.id
    ).delete(synchronize_session=False)

    try:
        db.delete(document)
        db.commit()

    except Exception:
        db.rollback()
        raise

    # Remove the file from Supabase Storage
    storage_service.delete_file(object_key)

    return True
