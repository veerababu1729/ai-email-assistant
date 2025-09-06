"""
Pydantic schemas for authentication-related API endpoints.
"""
from typing import Optional
from pydantic import BaseModel, EmailStr


class Token(BaseModel):
    """Schema for JWT token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    """Schema for token data."""
    user_id: Optional[int] = None
    email: Optional[str] = None


class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    is_active: bool = True


class UserCreate(UserBase):
    """Schema for creating a new user."""
    password: str


class UserUpdate(BaseModel):
    """Schema for updating a user."""
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = None
    notification_preferences: Optional[dict] = None
    dashboard_preferences: Optional[dict] = None


class UserResponse(UserBase):
    """Schema for user response."""
    id: int
    is_admin: bool = False
    created_at: str
    last_login: Optional[str] = None
    
    class Config:
        from_attributes = True


class GmailAuthRequest(BaseModel):
    """Schema for Gmail OAuth request."""
    pass


class GmailAuthResponse(BaseModel):
    """Schema for Gmail OAuth response."""
    auth_url: str
    state: str


class GmailCallbackRequest(BaseModel):
    """Schema for Gmail OAuth callback."""
    code: str
    state: str


class LoginRequest(BaseModel):
    """Schema for login request."""
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    """Schema for login response."""
    user: UserResponse
    token: Token
    gmail_connected: bool = False
