from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def check_year(value):
    if value is not None:
        latest = date.today().year + 5
        if value < 1888 or value > latest:
            raise ValueError(f"release_year must be between 1888 and {latest}")
    return value


class MovieCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1, max_length=255)
    director: Optional[str] = Field(default=None, max_length=255)
    release_year: Optional[int] = None

    _check_year = field_validator("release_year")(check_year)


class MovieUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    director: Optional[str] = Field(default=None, max_length=255)
    release_year: Optional[int] = None
    rating: Optional[Decimal] = Field(default=None, ge=0, le=10, max_digits=3, decimal_places=1)

    _check_year = field_validator("release_year")(check_year)


    @model_validator(mode="after")
    def check_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if "title" in self.model_fields_set and self.title is None:
            raise ValueError("title cannot be null")
        return self


class MovieOut(BaseModel):
    id: int
    title: str
    director: Optional[str] = None
    release_year: Optional[int] = None
    rating: Optional[float] = None
    enrichment_status: str
    created_at: datetime
    updated_at: datetime
