from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CatalogueBase(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str | None = Field(default=None, max_length=4000)
    price_amount: Decimal = Field(default=0, ge=0)
    currency: str = Field(default="UGX", min_length=3, max_length=8)
    price_unit: str = Field(default="PACKAGE", min_length=2, max_length=40)
    inclusions: list[str] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    optional_extras: list[str] = Field(default_factory=list)
    image_url: str | None = None

    @model_validator(mode="after")
    def clean_text(self):
        self.name = self.name.strip()
        self.currency = self.currency.strip().upper()
        self.price_unit = self.price_unit.strip().upper()
        if self.description:
            self.description = self.description.strip()
        return self


class VendorServiceCreate(CatalogueBase):
    category: str = Field(min_length=2, max_length=80)
    duration_minutes: int | None = Field(default=None, gt=0)
    is_active: bool = True
    sort_order: int = 0


class VendorServiceRead(VendorServiceCreate):
    id: UUID
    vendor_user_id: UUID
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class VendorServiceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=4000)
    price_amount: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=8)
    price_unit: str | None = Field(default=None, min_length=2, max_length=40)
    duration_minutes: int | None = Field(default=None, gt=0)
    inclusions: list[str] | None = None
    exclusions: list[str] | None = None
    optional_extras: list[str] | None = None
    image_url: str | None = None
    is_active: bool | None = None
    sort_order: int | None = None


class VendorPackageCreate(CatalogueBase):
    promotional_label: str | None = Field(default=None, max_length=120)
    is_active: bool = True
    sort_order: int = 0
    service_ids: list[UUID] = Field(default_factory=list)


class VendorPackageRead(VendorPackageCreate):
    id: UUID
    vendor_user_id: UUID
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class VendorPackageUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    description: str | None = Field(default=None, max_length=4000)
    price_amount: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=8)
    price_unit: str | None = Field(default=None, min_length=2, max_length=40)
    inclusions: list[str] | None = None
    exclusions: list[str] | None = None
    optional_extras: list[str] | None = None
    promotional_label: str | None = Field(default=None, max_length=120)
    image_url: str | None = None
    is_active: bool | None = None
    sort_order: int | None = None
    service_ids: list[UUID] | None = None


class VendorMediaRead(BaseModel):
    id: UUID
    vendor_user_id: UUID
    service_id: UUID | None = None
    package_id: UUID | None = None
    media_kind: str
    media_url: str
    alt_text: str
    caption: str | None = None
    sort_order: int

    model_config = ConfigDict(from_attributes=True)


class VendorMarketplaceDetailRead(BaseModel):
    user_id: UUID
    business_name: str
    category: str
    contact_email: str | None = None
    contact_phone: str | None = None
    location: str | None = None
    bio: str | None = None
    status: str
    portfolio: list[dict]
    media: list[VendorMediaRead]
    services: list[VendorServiceRead]
    packages: list[VendorPackageRead]


class VendorEnquiryCreate(BaseModel):
    vendor_user_id: UUID
    subject: str = Field(min_length=2, max_length=180)
    message: str = Field(min_length=5, max_length=4000)
    service_id: UUID | None = None
    package_id: UUID | None = None


class VendorEnquiryRead(BaseModel):
    id: UUID
    project_id: UUID
    vendor_user_id: UUID | None
    project_vendor_id: UUID | None = None
    requested_by: UUID
    service_id: UUID | None = None
    package_id: UUID | None = None
    subject: str
    message: str
    status: str
    quote_amount: Decimal | None = None
    quote_currency: str
    quote_notes: str | None = None
    responded_at: datetime | None = None
    approved_at: datetime | None = None
    booking_id: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class VendorEnquiryResponse(BaseModel):
    status: str = Field(pattern="^(QUOTED|DECLINED|CLOSED)$")
    quote_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    quote_notes: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def require_quote_amount(self):
        if self.status == "QUOTED" and self.quote_amount is None:
            raise ValueError("Enter the quoted amount")
        return self


class VendorQuoteApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quote_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    quote_currency: str = Field(pattern=r"^[A-Z]{3}$")
    quote_notes: str | None = Field(default=None, max_length=4000)


class VendorQuoteConfirmation(BaseModel):
    booking_id: UUID
    budget_item_id: UUID


class ManualSupplierQuote(BaseModel):
    project_vendor_id: UUID
    subject: str = Field(min_length=2, max_length=180)
    quote_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    quote_currency: str = Field(default="UGX", pattern=r"^[A-Z]{3}$")
    quote_notes: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def clean_subject(self):
        self.subject = self.subject.strip()
        if len(self.subject) < 2:
            raise ValueError("Enter a quotation title")
        return self
