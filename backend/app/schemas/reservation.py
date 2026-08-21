from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class ReservationCreate(BaseModel):
    book_id: int


class ReservationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    book_id: int
    status: str
    queue_position: int
    created_at: datetime
    fulfilled_at: Optional[datetime] = None
    book_title: Optional[str] = None
    book_author: Optional[str] = None
    username: Optional[str] = None
