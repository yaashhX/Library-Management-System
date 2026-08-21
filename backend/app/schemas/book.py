from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class BookBase(BaseModel):
    title: str
    author: str
    genre: str
    isbn: Optional[str] = None
    total_copies: int = 1


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    genre: Optional[str] = None
    isbn: Optional[str] = None
    total_copies: Optional[int] = None


class BookResponse(BookBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    available_copies: int
    created_at: datetime
    updated_at: datetime
