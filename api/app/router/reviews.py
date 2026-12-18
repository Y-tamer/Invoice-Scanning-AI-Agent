
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.schemas import (
    ReviewCreate,
    ReviewUpdate,
    ReviewResponse
)
from app.services import review_service


router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"]
)


# CREATE
@router.post("/", response_model=ReviewResponse, status_code=201)
def create_review(
    review_data: ReviewCreate,
    db: Session = Depends(get_db)
):
    try:
        return review_service.create_review(
            db=db,
            document_id=review_data.document_id,
            reason=review_data.reason
        )
    except ValueError as e:
        message = str(e)
        status_code = 404 if message == "Document not found" else 409
        raise HTTPException(status_code=status_code, detail=message)
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to create review")


# READ ALL
@router.get("/", response_model=list[ReviewResponse])
def get_reviews(db: Session = Depends(get_db)):
    return review_service.get_reviews(db)


# READ BY STATUS
@router.get("/status/{status}", response_model=list[ReviewResponse])
def get_reviews_by_status(
    status: str,
    db: Session = Depends(get_db)
):
    try:
        return review_service.get_reviews_by_status(db, status)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# READ ONE
@router.get("/{review_id}", response_model=ReviewResponse)
def get_review(
    review_id: int,
    db: Session = Depends(get_db)
):
    review = review_service.get_review(db, review_id)

    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    return review


# UPDATE
@router.patch("/{review_id}", response_model=ReviewResponse)
def update_review(
    review_id: int,
    review_data: ReviewUpdate,
    db: Session = Depends(get_db)
):
    review = review_service.get_review(db, review_id)

    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    update_data = review_data.model_dump(exclude_unset=True)

    try:
        return review_service.update_review(
            db=db,
            review=review,
            reason=update_data.get("reason"),
            reviewer_notes=update_data.get("reviewer_notes"),
            status=update_data.get("status")
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to update review")


# DELETE
@router.delete("/{review_id}")
def delete_review(
    review_id: int,
    db: Session = Depends(get_db)
):
    review = review_service.get_review(db, review_id)

    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    try:
        review_service.delete_review(db, review)
        return {"message": "Review deleted successfully"}
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to delete review")
