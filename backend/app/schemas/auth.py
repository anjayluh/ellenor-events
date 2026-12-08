from uuid import UUID

from enum import StrEnum

from pydantic import BaseModel, EmailStr, Field


class AccountType(StrEnum):
    EVENT_OWNER = "EVENT_OWNER"
    SERVICE_PROVIDER = "SERVICE_PROVIDER"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class RegisterRequest(LoginRequest):
    name: str | None = None
    account_type: AccountType = AccountType.EVENT_OWNER


class PasswordResetRequest(BaseModel):
    email: EmailStr


class ConfirmationResendRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    access_token: str = Field(min_length=10)
    password: str = Field(min_length=8)


class SessionRefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class AuthUser(BaseModel):
    id: UUID
    name: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    account_type: AccountType = AccountType.EVENT_OWNER
    status: str = "ACTIVE"


class AuthToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str | None = None
    expires_in: int | None = None
    expires_at: int | None = None
    user: AuthUser


class AuthMessage(BaseModel):
    status: str
    message: str
