from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class BorrowingCreate(BaseModel):
    book_id: int


class BorrowingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    book_id: int
    borrow_date: datetime
    due_date: datetime
    return_date: Optional[datetime] = None
    status: str
    book_title: Optional[str] = None
    book_author: Optional[str] = None
