from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Sku = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Cents = Annotated[int, Field(ge=0, strict=True)]
Stock = Annotated[int, Field(ge=0, strict=True)]


class ProductCreate(BaseModel):
    sku: Sku
    name: Name
    price_cents: Cents
    stock: Stock


class ProductUpdate(BaseModel):
    name: Name | None = None
    price_cents: Cents | None = None
    stock: Stock | None = None

    @field_validator("name", "price_cents", "stock", mode="before")
    @classmethod
    def reject_explicit_null(cls, value):
        # Omit a field to leave it unchanged; sending null is an error.
        if value is None:
            raise ValueError("may be omitted but not null")
        return value


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    price_cents: int
    stock: int
    created_at: datetime


class OrderItemIn(BaseModel):
    product_id: int
    quantity: Annotated[int, Field(gt=0, strict=True)]


class OrderCreate(BaseModel):
    items: Annotated[list[OrderItemIn], Field(min_length=1)]


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    quantity: int
    unit_price_cents: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    created_at: datetime
    items: list[OrderItemOut]
    total_cents: int
