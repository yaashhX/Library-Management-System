from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.user import User
from app.models.book import Book
from app.models.borrowing import Borrowing
from app.models.fine import Fine
from app.dependencies.auth import get_current_admin_user
from app.utils import utcnow

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    total_books = db.query(Book).count()
    total_copies = db.query(func.sum(Book.total_copies)).scalar() or 0
    available_copies = db.query(func.sum(Book.available_copies)).scalar() or 0
    total_users = db.query(User).filter(User.role == "user").count()
    active_borrowings = db.query(Borrowing).filter(Borrowing.status == "active").count()
    overdue_borrowings = (
        db.query(Borrowing)
        .filter(
            Borrowing.status == "active",
            Borrowing.due_date < utcnow(),
        )
        .count()
    )
    total_fines = db.query(func.sum(Fine.amount)).scalar() or 0
    unpaid_fines = (
        db.query(func.sum(Fine.amount))
        .filter(Fine.paid == 0)
        .scalar()
        or 0
    )
    # Most borrowed books
    popular = (
        db.query(
            Book.title,
            Book.author,
            func.count(Borrowing.id).label("borrow_count"),
        )
        .join(Borrowing, Borrowing.book_id == Book.id)
        .group_by(Book.id)
        .order_by(func.count(Borrowing.id).desc())
        .limit(5)
        .all()
    )
    popular_books = [
        {"title": p.title, "author": p.author, "borrow_count": p.borrow_count}
        for p in popular
    ]

    return {
        "total_books": total_books,
        "total_copies": total_copies,
        "available_copies": available_copies,
        "total_users": total_users,
        "active_borrowings": active_borrowings,
        "overdue_borrowings": overdue_borrowings,
        "total_fines": total_fines,
        "unpaid_fines": unpaid_fines,
        "popular_books": popular_books,
    }
