from fastapi import APIRouter, Depends, HTTPException, status as http_status
from sqlalchemy.orm import Session
from datetime import timedelta

from app.database import get_db
from app.models.user import User, UserRole
from app.models.book import Book
from app.models.borrowing import Borrowing
from app.models.fine import Fine
from app.schemas.borrowing import BorrowingCreate, BorrowingResponse
from app.dependencies.auth import get_current_user, get_current_admin_user
from app.utils import utcnow

router = APIRouter(prefix="/api/borrowings", tags=["borrowings"])

# Business rules — centralized
FINE_PER_DAY = 10  # ₹10 per overdue day
LOAN_PERIOD_DAYS = 14
MAX_ACTIVE_BORROWINGS = 5


def get_overdue_status(borrowing):
    """Determine the effective status including overdue."""
    if borrowing.status == "returned":
        return "returned"
    if borrowing.status == "active" and utcnow() > borrowing.due_date:
        return "overdue"
    return "active"


@router.post("/", response_model=BorrowingResponse, status_code=http_status.HTTP_201_CREATED)
def borrow_book(
    borrowing: BorrowingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Check if book exists
    book = db.query(Book).filter(Book.id == borrowing.book_id).first()
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    # Check availability
    if book.available_copies <= 0:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="No copies available for borrowing"
        )
    # Check if user already has active borrowing for this book
    existing_borrowing = (
        db.query(Borrowing)
        .filter(
            Borrowing.user_id == current_user.id,
            Borrowing.book_id == borrowing.book_id,
            Borrowing.status == "active",
        )
        .first()
    )
    if existing_borrowing:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="You already have an active borrowing for this book"
        )
    # Check borrowing limit
    active_count = (
        db.query(Borrowing)
        .filter(
            Borrowing.user_id == current_user.id,
            Borrowing.status == "active",
        )
        .count()
    )
    if active_count >= MAX_ACTIVE_BORROWINGS:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Borrowing limit reached ({MAX_ACTIVE_BORROWINGS} active books max)"
        )
    # Create borrowing
    borrow_date = utcnow()
    due_date = borrow_date + timedelta(days=LOAN_PERIOD_DAYS)
    db_borrowing = Borrowing(
        user_id=current_user.id,
        book_id=borrowing.book_id,
        borrow_date=borrow_date,
        due_date=due_date,
        status="active",
    )
    db.add(db_borrowing)
    # Update available copies
    book.available_copies -= 1
    db.commit()
    db.refresh(db_borrowing)
    return {
        "id": db_borrowing.id,
        "user_id": db_borrowing.user_id,
        "book_id": db_borrowing.book_id,
        "borrow_date": db_borrowing.borrow_date,
        "due_date": db_borrowing.due_date,
        "return_date": db_borrowing.return_date,
        "status": get_overdue_status(db_borrowing),
        "book_title": book.title,
        "book_author": book.author,
    }


@router.post("/{borrowing_id}/return", response_model=BorrowingResponse)
def return_book(
    borrowing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    borrowing = db.query(Borrowing).filter(Borrowing.id == borrowing_id).first()
    if borrowing is None:
        raise HTTPException(status_code=404, detail="Borrowing not found")
    # Check if user owns this borrowing (or is admin)
    if borrowing.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Not authorized to return this book"
        )
    if borrowing.status != "active":
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="This book has already been returned"
        )
    # Process return
    return_date = utcnow()
    borrowing.return_date = return_date
    borrowing.status = "returned"
    # Update available copies
    book = db.query(Book).filter(Book.id == borrowing.book_id).first()
    book.available_copies += 1
    # Calculate fine if overdue
    if return_date > borrowing.due_date:
        days_late = (return_date - borrowing.due_date).days
        fine_amount = days_late * FINE_PER_DAY
        fine = Fine(
            user_id=borrowing.user_id,
            borrowing_id=borrowing.id,
            amount=fine_amount,
            reason=f"Overdue by {days_late} days",
        )
        db.add(fine)
    db.commit()
    db.refresh(borrowing)
    return {
        "id": borrowing.id,
        "user_id": borrowing.user_id,
        "book_id": borrowing.book_id,
        "borrow_date": borrowing.borrow_date,
        "due_date": borrowing.due_date,
        "return_date": borrowing.return_date,
        "status": "returned",
        "book_title": book.title,
        "book_author": book.author,
    }


@router.get("/my", response_model=list[BorrowingResponse])
def get_my_borrowings(
    filter_status: str = "all",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Borrowing).filter(Borrowing.user_id == current_user.id)
    if filter_status == "active":
        query = query.filter(Borrowing.status == "active")
    elif filter_status == "returned":
        query = query.filter(Borrowing.status == "returned")
    borrowings = query.order_by(Borrowing.borrow_date.desc()).all()
    result = []
    for b in borrowings:
        book = db.query(Book).filter(Book.id == b.book_id).first()
        result.append({
            "id": b.id,
            "user_id": b.user_id,
            "book_id": b.book_id,
            "borrow_date": b.borrow_date,
            "due_date": b.due_date,
            "return_date": b.return_date,
            "status": get_overdue_status(b),
            "book_title": book.title if book else None,
            "book_author": book.author if book else None,
        })
    return result


@router.get("/user/{user_id}", response_model=list[BorrowingResponse])
def get_user_borrowings(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Admin endpoint: view any user's borrowings."""
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    borrowings = (
        db.query(Borrowing)
        .filter(Borrowing.user_id == user_id)
        .order_by(Borrowing.borrow_date.desc())
        .all()
    )
    result = []
    for b in borrowings:
        book = db.query(Book).filter(Book.id == b.book_id).first()
        result.append({
            "id": b.id,
            "user_id": b.user_id,
            "book_id": b.book_id,
            "borrow_date": b.borrow_date,
            "due_date": b.due_date,
            "return_date": b.return_date,
            "status": get_overdue_status(b),
            "book_title": book.title if book else None,
            "book_author": book.author if book else None,
        })
    return result


@router.get("/", response_model=list[BorrowingResponse])
def get_all_borrowings(
    filter_status: str = "all",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    query = db.query(Borrowing)
    if filter_status == "active":
        query = query.filter(Borrowing.status == "active")
    elif filter_status == "returned":
        query = query.filter(Borrowing.status == "returned")
    borrowings = query.order_by(Borrowing.borrow_date.desc()).all()
    result = []
    for b in borrowings:
        book = db.query(Book).filter(Book.id == b.book_id).first()
        result.append({
            "id": b.id,
            "user_id": b.user_id,
            "book_id": b.book_id,
            "borrow_date": b.borrow_date,
            "due_date": b.due_date,
            "return_date": b.return_date,
            "status": get_overdue_status(b),
            "book_title": book.title if book else None,
            "book_author": book.author if book else None,
        })
    return result
