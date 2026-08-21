from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.models.user import User, UserRole
from app.models.book import Book
from app.models.reservation import Reservation
from app.schemas.reservation import ReservationCreate, ReservationResponse
from app.dependencies.auth import get_current_user, get_current_admin_user

router = APIRouter(prefix="/api/reservations", tags=["reservations"])


@router.post("/", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED)
def reserve_book(
    reservation: ReservationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Check if book exists
    book = db.query(Book).filter(Book.id == reservation.book_id).first()
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    # Check if book is actually unavailable
    if book.available_copies > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Book is currently available — borrow it directly instead"
        )
    # Check if user already has an active reservation for this book
    existing = (
        db.query(Reservation)
        .filter(
            Reservation.user_id == current_user.id,
            Reservation.book_id == reservation.book_id,
            Reservation.status == "waiting",
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have a pending reservation for this book"
        )
    # Determine queue position
    max_position = (
        db.query(Reservation)
        .filter(
            Reservation.book_id == reservation.book_id,
            Reservation.status == "waiting",
        )
        .count()
    )
    new_reservation = Reservation(
        user_id=current_user.id,
        book_id=reservation.book_id,
        queue_position=max_position + 1,
        status="waiting",
    )
    db.add(new_reservation)
    db.commit()
    db.refresh(new_reservation)
    return {
        "id": new_reservation.id,
        "user_id": new_reservation.user_id,
        "book_id": new_reservation.book_id,
        "status": new_reservation.status,
        "queue_position": new_reservation.queue_position,
        "created_at": new_reservation.created_at,
        "fulfilled_at": new_reservation.fulfilled_at,
        "book_title": book.title,
        "book_author": book.author,
        "username": current_user.username,
    }


@router.delete("/{reservation_id}", status_code=status.HTTP_200_OK)
def cancel_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if reservation is None:
        raise HTTPException(status_code=404, detail="Reservation not found")
    if reservation.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to cancel this reservation"
        )
    if reservation.status != "waiting":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only cancel waiting reservations"
        )
    reservation.status = "cancelled"
    db.commit()
    return {"message": "Reservation cancelled"}


@router.get("/my", response_model=list[ReservationResponse])
def get_my_reservations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reservations = (
        db.query(Reservation)
        .filter(Reservation.user_id == current_user.id)
        .order_by(Reservation.created_at.desc())
        .all()
    )
    result = []
    for r in reservations:
        book = db.query(Book).filter(Book.id == r.book_id).first()
        result.append({
            "id": r.id,
            "user_id": r.user_id,
            "book_id": r.book_id,
            "status": r.status,
            "queue_position": r.queue_position,
            "created_at": r.created_at,
            "fulfilled_at": r.fulfilled_at,
            "book_title": book.title if book else None,
            "book_author": book.author if book else None,
            "username": current_user.username,
        })
    return result


@router.get("/", response_model=list[ReservationResponse])
def get_all_reservations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    reservations = (
        db.query(Reservation)
        .order_by(Reservation.created_at.desc())
        .all()
    )
    result = []
    for r in reservations:
        user = db.query(User).filter(User.id == r.user_id).first()
        book = db.query(Book).filter(Book.id == r.book_id).first()
        result.append({
            "id": r.id,
            "user_id": r.user_id,
            "book_id": r.book_id,
            "status": r.status,
            "queue_position": r.queue_position,
            "created_at": r.created_at,
            "fulfilled_at": r.fulfilled_at,
            "book_title": book.title if book else None,
            "book_author": book.author if book else None,
            "username": user.username if user else None,
        })
    return result
