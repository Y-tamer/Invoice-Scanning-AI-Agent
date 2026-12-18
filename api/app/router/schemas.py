
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Document, Review
from app.schemas.schemas import (
    ReviewCreate,
    ReviewUpdate,
    ReviewResponse
)


router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"]
)


# CREATE: Create a review for an existing document
@router.post("/", response_model=ReviewResponse, status_code=201)
def create_review(
    review_data: ReviewCreate,
    db: Session = Depends(get_db)
):

    document = db.query(Document).filter(
        Document.id == review_data.document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    existing_review = db.query(Review).filter(
        Review.document_id == review_data.document_id
    ).first()

    if existing_review:
        raise HTTPException(
            status_code=409,
            detail="A review already exists for this document"
        )

    review = Review(**review_data.model_dump())

    try:
        db.add(review)
        db.commit()
        db.refresh(review)

        return review

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to create review"
        )


# READ: Retrieve all reviews
@router.get("/", response_model=list[ReviewResponse])
def get_reviews(db: Session = Depends(get_db)):

    reviews = db.query(Review).all()

    return reviews


# READ: Retrieve one review
@router.get("/{review_id}", response_model=ReviewResponse)
def get_review(
    review_id: int,
    db: Session = Depends(get_db)
):

    review = db.query(Review).filter(
        Review.id == review_id
    ).first()

    if review is None:
        raise HTTPException(
            status_code=404,
            detail="Review not found"
        )

    return review


# UPDATE: Update review information
@router.patch("/{review_id}", response_model=ReviewResponse)
def update_review(
    review_id: int,
    review_data: ReviewUpdate,
    db: Session = Depends(get_db)
):

    review = db.query(Review).filter(
        Review.id == review_id
    ).first()

    if review is None:
        raise HTTPException(
            status_code=404,
            detail="Review not found"
        )

    update_data = review_data.model_dump(exclude_unset=True)

    if "status" in update_data:
        allowed_statuses = {
            "pending",
            "approved",
            "rejected"
        }

        if update_data["status"] not in allowed_statuses:
            raise HTTPException(
                status_code=400,
                detail="Invalid review status"
            )

        if update_data["status"] == "pending":
            review.reviewed_at = None
        else:
            review.reviewed_at = datetime.now(timezone.utc)

    for field, value in update_data.items():
        setattr(review, field, value)

    try:
        db.commit()
        db.refresh(review)

        return review

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to update review"
        )


# DELETE: Delete a review
@router.delete("/{review_id}")
def delete_review(
    review_id: int,
    db: Session = Depends(get_db)
):

    review = db.query(Review).filter(
        Review.id == review_id
    ).first()

    if review is None:
        raise HTTPException(
            status_code=404,
            detail="Review not found"
        )

    try:
        db.delete(review)
        db.commit()

        return {
            "message": "Review deleted successfully"
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to delete review"
        )
