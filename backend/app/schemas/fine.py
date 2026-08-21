from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class FineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    borrowing_id: int
    amount: float
    reason: Optional[str] = None
    paid: int
    paid_date: Optional[datetime] = None
    created_at: datetime
    book_title: Optional[str] = None
    username: Optional[str] = None
