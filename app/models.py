from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


LunchStatus = Literal["ok", "partial", "not_found", "error"]


class LunchResult(BaseModel):
    name: str
    items: list[str] = Field(default_factory=list)
    price: str | None = None
    google_rating: float | None = None
    google_review_count: int | None = None
    source_url: str | None = None
    image_url: str | None = None
    status: LunchStatus = "not_found"
    message: str | None = None
    updated_at: datetime | None = None


class LunchResponse(BaseModel):
    app_name: str
    date: str
    updated_at: datetime | None = None
    lunches: list[LunchResult]
