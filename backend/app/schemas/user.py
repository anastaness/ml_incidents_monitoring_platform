import re

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserRegister(BaseModel):
    login: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8)

    @field_validator("login")
    @classmethod
    def validate_login(cls, value: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9._-]{3,32}", value):
            raise ValueError(
                "Login must contain only Latin letters, digits, dots, "
                "underscores or hyphens"
            )
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not re.search(r"[A-Z]", value):
            raise ValueError("Password must contain an uppercase letter")

        if not re.search(r"[a-z]", value):
            raise ValueError("Password must contain a lowercase letter")

        if not re.search(r"\d", value):
            raise ValueError("Password must contain a digit")

        if not re.search(r"[^A-Za-z0-9]", value):
            raise ValueError("Password must contain a special character")

        return value


class UserResponse(BaseModel):
    id: int
    login: str

    model_config = ConfigDict(from_attributes=True)
class UserLogin(BaseModel):
    login: str = Field(min_length=3, max_length=32)
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
