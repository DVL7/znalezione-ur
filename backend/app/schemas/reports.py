from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.listing import ListQuery, Page
from app.schemas.items import IdPath

__all__ = ["IdPath"]


class LostReportIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=5000)
    lost_from: date
    lost_to: date
    building: str = Field(min_length=1, max_length=200)
    category_id: int | None = None

    @field_validator("title", "description", "building")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("category_id", mode="before")
    @classmethod
    def empty_category(cls, value):
        if value in ("", None):
            return None
        return value


class LostReportPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1, max_length=5000)
    lost_at: date | None = None
    lost_from: date | None = None
    lost_to: date | None = None
    location: str | None = Field(default=None, min_length=1, max_length=200)
    building: str | None = Field(default=None, min_length=1, max_length=200)
    category_id: int | None = None

    @field_validator("title", "description", "location", "building")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value

    @field_validator("category_id", mode="before")
    @classmethod
    def empty_category(cls, value):
        if value in ("", None):
            return None
        return value


class LostReportOut(BaseModel):
    id: int
    title: str
    description: str
    lost_at: date
    lost_from: date
    lost_to: date
    location: str
    building: str
    status: str
    category: str | None
    category_id: int | None
    photo_url: str | None = None


class LostReportPage(Page[LostReportOut]):
    pass


class LostReportQuery(ListQuery):
    sort: Literal["lost_from", "title", "id"] | None = None
