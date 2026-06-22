from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Any, Dict
from datetime import datetime

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str = Field(..., min_length=6, description="Password must be at least 6 characters")

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None # "user", "admin"
    status: Optional[str] = None # "active", "suspended"

class UserResponse(UserBase):
    id: int
    role: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Authentication & Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class TokenData(BaseModel):
    email: Optional[str] = None
    user_id: Optional[int] = None
    role: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

# Password Reset Schemas
class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6)

# Passkey (WebAuthn) Schemas
class PasskeyRegisterOptionsResponse(BaseModel):
    options: Dict[str, Any] # Serialized registration options

class PasskeyRegisterVerifyRequest(BaseModel):
    email: EmailStr
    credential: Dict[str, Any] # Registration response from the browser credential API

class PasskeyLoginOptionsResponse(BaseModel):
    options: Dict[str, Any] # Serialized assertion options

class PasskeyLoginVerifyRequest(BaseModel):
    email: EmailStr
    credential: Dict[str, Any] # Assertion response from the browser credential API

# OAuth Schemas
class OAuthRequest(BaseModel):
    provider: str # "google", "github"
    code: str # Auth code received from OAuth flow
    redirect_uri: str # The frontend redirect URI
