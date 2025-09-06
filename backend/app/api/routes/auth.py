"""
Authentication routes for user login and Gmail OAuth.
"""
from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token, 
    create_gmail_auth_url, 
    exchange_code_for_token,
    verify_password,
    get_password_hash
)
from app.models.email import User
from app.schemas.auth import (
    Token, 
    UserResponse, 
    LoginRequest, 
    LoginResponse,
    GmailAuthResponse,
    GmailCallbackRequest
)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=LoginResponse)
async def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
) -> Any:
    """User login with email and password."""
    # Check if user exists
    user = db.query(User).filter(User.email == login_data.email).first()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Verify password
    if not user.hashed_password or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email},
        expires_delta=access_token_expires
    )
    
    # Update last login
    from datetime import datetime
    user.last_login = datetime.utcnow()
    db.commit()
    
    # Check Gmail connection status
    gmail_connected = bool(user.gmail_credentials)
    
    return LoginResponse(
        user=UserResponse(
            id=user.id,
            email=user.email,
            is_active=user.is_active,
            is_admin=user.is_admin,
            created_at=user.created_at.isoformat(),
            last_login=user.last_login.isoformat() if user.last_login else None
        ),
        token=Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60
        ),
        gmail_connected=gmail_connected
    )


@router.post("/register", response_model=UserResponse)
async def register(
    email: str,
    password: str,
    db: Session = Depends(get_db)
) -> Any:
    """Register a new user."""
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user
    hashed_password = get_password_hash(password)
    user = User(
        email=email,
        hashed_password=hashed_password,
        is_active=True,
        is_admin=False
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return UserResponse(
        id=user.id,
        email=user.email,
        is_active=user.is_active,
        is_admin=user.is_admin,
        created_at=user.created_at.isoformat(),
        last_login=None
    )


@router.get("/gmail/auth", response_model=GmailAuthResponse)
async def gmail_auth() -> Any:
    """Initiate Gmail OAuth flow."""
    try:
        auth_url = create_gmail_auth_url()
        return GmailAuthResponse(
            auth_url=auth_url,
            state="gmail_auth_state"  # In production, use a proper state parameter
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate Gmail auth: {str(e)}"
        )


@router.post("/gmail/callback")
async def gmail_callback(
    callback_data: GmailCallbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Handle Gmail OAuth callback."""
    try:
        # Exchange code for token
        credentials_json = exchange_code_for_token(callback_data.code)
        
        # Store credentials in user record
        current_user.gmail_credentials = credentials_json
        db.commit()
        
        return {"message": "Gmail connected successfully", "connected": True}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to connect Gmail: {str(e)}"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
) -> Any:
    """Get current user information."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        is_active=current_user.is_active,
        is_admin=current_user.is_admin,
        created_at=current_user.created_at.isoformat(),
        last_login=current_user.last_login.isoformat() if current_user.last_login else None
    )


@router.post("/logout")
async def logout() -> Any:
    """User logout (client-side token removal)."""
    return {"message": "Successfully logged out"}


@router.get("/gmail/status")
async def gmail_status(
    current_user: User = Depends(get_current_user)
) -> Any:
    """Check Gmail connection status."""
    if not current_user.gmail_credentials:
        return {"connected": False, "error": "No Gmail credentials found"}
    
    try:
        from app.services.email_service import EmailService
        email_service = EmailService(current_user.gmail_credentials)
        status_info = email_service.get_connection_status()
        return status_info
    except Exception as e:
        return {"connected": False, "error": str(e)}
