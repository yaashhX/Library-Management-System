from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
import enum

from app.database import Base
from app.utils import utcnow


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="user")
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=utcnow)

    borrowings = relationship("Borrowing", back_populates="user")
    fines = relationship("Fine", back_populates="user")
    reservations = relationship("Reservation", back_populates="user")
