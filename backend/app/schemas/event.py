from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


class EventCategory(StrEnum):
    CONCERT = "concert"
    CONFERENCE = "conference"
    SPORTS = "sports"
    THEATRE = "theatre"


def _normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("event_datetime must include a timezone offset")
    return value.astimezone(UTC)


class EventCreateRequest(BaseModel):
    event_code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: EventCategory
    event_datetime: datetime
    ticket_price: Decimal = Field(ge=Decimal("0"), max_digits=10, decimal_places=2)
    seats_available: int = Field(ge=0)

    @field_validator("category", mode="before")
    @classmethod
    def normalize_category(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("event_datetime")
    @classmethod
    def validate_event_datetime(cls, value: datetime) -> datetime:
        return _normalize_utc(value)


class EventUpdateRequest(BaseModel):
    event_code: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    venue: str | None = Field(default=None, min_length=1, max_length=200)
    category: EventCategory | None = None
    event_datetime: datetime | None = None
    ticket_price: Decimal | None = Field(
        default=None, ge=Decimal("0"), max_digits=10, decimal_places=2
    )
    seats_available: int | None = Field(default=None, ge=0)

    @field_validator("category", mode="before")
    @classmethod
    def normalize_category(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("event_datetime")
    @classmethod
    def validate_event_datetime(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return _normalize_utc(value)


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_datetime: datetime
    ticket_price: Decimal
    seats_available: int
    created_at: datetime
    updated_at: datetime


class AddSeatsRequest(BaseModel):
    seats: StrictInt = Field(ge=1)


class PaginatedEventsResponse(BaseModel):
    items: list[EventResponse]
    page: int
    page_size: int
    total: int
