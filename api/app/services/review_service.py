
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.database.models import Review, Document


ALLOWED_REVIEW_STATUSES = {"pending", "approved", "rejected"}


# CREATE
def create_review(db: Session, document_id: int, reason: str):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise ValueError("Document not found")

    existing_review = db.query(Review).filter(
        Review.document_id == document_id
    ).first()

    if existing_review:
        raise ValueError("A review already exists for this document")

    review = Review(
        document_id=document_id,
        reason=reason,
        status="pending"
    )

    document.status = "needs_review"

    try:
        db.add(review)
        db.commit()
        db.refresh(review)
        return review
    except Exception:
        db.rollback()
        raise


# READ ALL
def get_reviews(db: Session):
    return db.query(Review).all()


# READ BY STATUS
def get_reviews_by_status(db: Session, status: str):
    if status not in ALLOWED_REVIEW_STATUSES:
        raise ValueError("Invalid review status")

    return db.query(Review).filter(
        Review.status == status
    ).all()


# READ ONE
def get_review(db: Session, review_id: int):
    return db.query(Review).filter(
        Review.id == review_id
    ).first()


# UPDATE
def update_review(
    db: Session,
    review: Review,
    reason: str | None = None,
    reviewer_notes: str | None = None,
    status: str | None = None
):
    if status is not None and status not in ALLOWED_REVIEW_STATUSES:
        raise ValueError("Invalid review status")

    if reason is not None:
        review.reason = reason

    if reviewer_notes is not None:
        review.reviewer_notes = reviewer_notes

    if status is not None:
        review.status = status

        document = db.query(Document).filter(
            Document.id == review.document_id
        ).first()

        if status == "pending":
            review.reviewed_at = None
            if document:
                document.status = "needs_review"

        else:
            review.reviewed_at = datetime.now(timezone.utc)

            if document:
                document.status = (
                    "approved" if status == "approved" else "failed"
                )

    try:
        db.commit()
        db.refresh(review)
        return review
    except Exception:
        db.rollback()
        raise


# DELETE
def delete_review(db: Session, review: Review):
    document = db.query(Document).filter(
        Document.id == review.document_id
    ).first()

    try:
        db.delete(review)

        if document and document.status == "needs_review":
            document.status = "pending"

        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
