from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.listing import ListQuery, Page


class NamedRef(BaseModel):
    id: int
    name: str


class PublicItemOut(BaseModel):
    id: int
    title: str
    description: str
    found_at: date
    found_building: str
    category: NamedRef | None
    collection_point: NamedRef | None


class PublicItemPage(Page[PublicItemOut]):
    pass


class StaffItemOut(PublicItemOut):
    inventory_no: str
    status: str


class StaffItemPage(Page[StaffItemOut]):
    pass


class ItemListQuery(ListQuery):
    sort: Literal["found_at", "title", "id"] | None = None
    category_id: int | None = None
    found_from: date | None = None
    found_to: date | None = None


class StaffItemQuery(ItemListQuery):
    status: Literal["published", "in_verification", "handed_over", "transferred"] | None = None


class NamedQuery(ListQuery):
    sort: Literal["name", "id"] | None = None


class NamedPage(Page[NamedRef]):
    pass


class IdPath(BaseModel):
    id: int = Field(description="Identyfikator zasobu")
