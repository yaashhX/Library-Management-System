from sqlalchemy import Column, Integer, ForeignKey, DateTime, Float, String
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils import utcnow


class Fine(Base):
    __tablename__ = "fines"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    borrowing_id = Column(Integer, ForeignKey("borrowings.id"), unique=True, nullable=False)
    amount = Column(Float, nullable=False)
    reason = Column(String, nullable=True)
    paid = Column(Integer, default=0)  # 0 = unpaid, 1 = paid
    paid_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="fines")
    borrowing = relationship("Borrowing", back_populates="fine")
