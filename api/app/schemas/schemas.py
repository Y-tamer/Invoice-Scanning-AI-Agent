
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict


# Document Schemas
class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    status: str
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


# Invoice Schemas
class InvoiceResponse(BaseModel):
    id: int
    document_id: int
    invoice_number: str | None = None
    supplier_name: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    currency: str | None = None
    subtotal: Decimal | None = None
    tax_amount: Decimal | None = None
    total_amount: Decimal | None = None

    model_config = ConfigDict(from_attributes=True)


# Review Schemas
class ReviewResponse(BaseModel):
    id: int
    document_id: int
    reason: str | None = None
    reviewer_notes: str | None = None
    status: str
    reviewed_at: datetime | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)

# Invoice Request Schemas

class InvoiceCreate(BaseModel):
    document_id: int
    invoice_number: str | None = None
    supplier_name: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    currency: str | None = None
    subtotal: Decimal | None = None
    tax_amount: Decimal | None = None
    total_amount: Decimal | None = None


class InvoiceUpdate(BaseModel):
    invoice_number: str | None = None
    supplier_name: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    currency: str | None = None
    subtotal: Decimal | None = None
    tax_amount: Decimal | None = None
    total_amount: Decimal | None = None


# Review Request Schemas

class ReviewCreate(BaseModel):
    document_id: int
    reason: str | None = None
    reviewer_notes: str | None = None
    status: Literal["pending", "approved", "rejected"] = "pending"


class ReviewUpdate(BaseModel):
    reason: str | None = None
    reviewer_notes: str | None = None
    status: Literal["pending", "approved", "rejected"] | None = None


from pydantic import BaseModel, Field
from datetime import date
from decimal import Decimal


class InvoiceExtraction(BaseModel):
    invoice_number: str | None = Field(default=None)
    supplier_name: str | None = Field(default=None)
    invoice_date: date | None = Field(default=None)
    due_date: date | None = Field(default=None)
    currency: str | None = Field(default=None)
    subtotal: Decimal | None = Field(default=None)
    tax_amount: Decimal | None = Field(default=None)
    total_amount: Decimal | None = Field(default=None)


from pydantic import BaseModel, EmailStr, ConfigDict


class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
class Token(BaseModel):
    access_token: str
    token_type: str