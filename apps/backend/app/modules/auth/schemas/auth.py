from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    username: str = Field(..., max_length=64)
    password: str = Field(..., max_length=255)

class RefreshRequest(BaseModel):
    refresh_token: str = Field(...)

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    must_change_password: bool = False

class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., max_length=255)
    new_password: str = Field(..., min_length=6, max_length=255)

class ChangeInitialPasswordRequest(BaseModel):
    initial_password: str = Field(..., max_length=255)
    new_password: str = Field(..., min_length=6, max_length=255)

class VerifyConfirmationPasswordRequest(BaseModel):
    confirmation_password: str = Field(...)

class ChangeConfirmationPasswordRequest(BaseModel):
    old_password: str = Field(...)
    new_password: str = Field(..., min_length=6)
