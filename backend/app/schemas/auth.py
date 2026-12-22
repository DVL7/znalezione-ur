from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.listing import ListQuery, Page


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=200)
    password_confirmation: str | None = None

    @field_validator("name", "email")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def strip_email(cls, value: str) -> str:
        return value.strip()


class TotpIn(BaseModel):
    mfa_token: str = Field(min_length=1)
    code: str = Field(min_length=6, max_length=8)


class ForgotIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)

    @field_validator("email")
    @classmethod
    def strip_email(cls, value: str) -> str:
        return value.strip()


class ResetIn(BaseModel):
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=200)


class UserOut(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    name: str
    role: str
    theme: str


class AdminUserOut(UserOut):
    is_active: bool


class AdminUserPage(Page[AdminUserOut]):
    pass


class AdminUserQuery(ListQuery):
    sort: Literal["email", "id", "role"] | None = None


class LoginOut(BaseModel):
    access_token: str | None = None
    user: UserOut | None = None
    totp_required: bool = False
    mfa_token: str | None = None


class AccessOut(BaseModel):
    access_token: str


class MessageOut(BaseModel):
    message: str


class ProfilePatch(BaseModel):
    theme: Literal["light", "dark"] | None = None
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)

    @field_validator("first_name", "last_name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value
