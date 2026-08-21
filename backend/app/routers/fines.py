from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
from app.models.fine import Fine
from app.models.borrowing import Borrowing
from app.models.book import Book
from app.schemas.fine import FineResponse
from app.dependencies.auth import get_current_user, get_current_admin_user
from app.utils import utcnow

router = APIRouter(prefix="/api/fines", tags=["fines"])


@router.get("/my", response_model=list[FineResponse])
def get_my_fines(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    fines = (
        db.query(Fine).filter(Fine.user_id == current_user.id).order_by(Fine.created_at.desc()).all()
    )
    result = []
    for f in fines:
        book = None
        if f.borrowing:
            book = db.query(Book).filter(Book.id == f.borrowing.book_id).first()
        result.append({
            "id": f.id,
            "user_id": f.user_id,
            "borrowing_id": f.borrowing_id,
            "amount": f.amount,
            "reason": f.reason,
            "paid": f.paid,
            "paid_date": f.paid_date,
            "created_at": f.created_at,
            "book_title": book.title if book else None,
            "username": current_user.username,
        })
    return result


@router.get("/", response_model=list[FineResponse])
def get_all_fines(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    fines = db.query(Fine).order_by(Fine.created_at.desc()).all()
    result = []
    for f in fines:
        user = db.query(User).filter(User.id == f.user_id).first()
        book = None
        if f.borrowing:
            book = db.query(Book).filter(Book.id == f.borrowing.book_id).first()
        result.append({
            "id": f.id,
            "user_id": f.user_id,
            "borrowing_id": f.borrowing_id,
            "amount": f.amount,
            "reason": f.reason,
            "paid": f.paid,
            "paid_date": f.paid_date,
            "created_at": f.created_at,
            "book_title": book.title if book else None,
            "username": user.username if user else None,
        })
    return result


@router.post("/{fine_id}/pay", response_model=FineResponse)
def pay_fine(
    fine_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    fine = db.query(Fine).filter(Fine.id == fine_id).first()
    if fine is None:
        raise HTTPException(status_code=404, detail="Fine not found")
    # Check if user owns this fine (or is admin)
    if fine.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to pay this fine"
        )
    if fine.paid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fine is already paid"
        )
    fine.paid = 1
    fine.paid_date = utcnow()
    db.commit()
    db.refresh(fine)
    book = None
    if fine.borrowing:
        book = db.query(Book).filter(Book.id == fine.borrowing.book_id).first()
    user = db.query(User).filter(User.id == fine.user_id).first()
    return {
        "id": fine.id,
        "user_id": fine.user_id,
        "borrowing_id": fine.borrowing_id,
        "amount": fine.amount,
        "reason": fine.reason,
        "paid": fine.paid,
        "paid_date": fine.paid_date,
        "created_at": fine.created_at,
        "book_title": book.title if book else None,
        "username": user.username if user else None,
    }
