"""
Pydantic schemas for email-related API endpoints.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field


class EmailBase(BaseModel):
    """Base email schema."""
    sender: str
    sender_email: EmailStr
    subject: str
    body: str
    timestamp: datetime


class EmailCreate(EmailBase):
    """Schema for creating a new email."""
    gmail_id: str
    pass


class EmailUpdate(BaseModel):
    """Schema for updating an email."""
    status: Optional[str] = None
    is_read: Optional[bool] = None
    sentiment: Optional[str] = None
    sentiment_confidence: Optional[float] = None
    priority: Optional[int] = None
    priority_reason: Optional[str] = None
    issue_type: Optional[str] = None
    urgency_indicators: Optional[List[str]] = None
    product_mentions: Optional[List[str]] = None
    contact_details: Optional[Dict[str, Any]] = None


class EmailResponse(EmailBase):
    """Schema for email response."""
    id: int
    gmail_id: str
    received_at: datetime
    sentiment: Optional[str] = None
    sentiment_confidence: Optional[float] = None
    priority: int = 0
    priority_reason: Optional[str] = None
    status: str = "new"
    is_read: bool = False
    response_generated: bool = False
    issue_type: Optional[str] = None
    urgency_indicators: Optional[List[str]] = None
    product_mentions: Optional[List[str]] = None
    contact_details: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


class EmailListResponse(BaseModel):
    """Schema for paginated email list response."""
    emails: List[EmailResponse]
    total: int
    page: int
    limit: int
    total_pages: int


class EmailFilter(BaseModel):
    """Schema for email filtering."""
    status: Optional[str] = None
    sentiment: Optional[str] = None
    priority_min: Optional[int] = None
    priority_max: Optional[int] = None
    sender: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    search: Optional[str] = None


class ResponseBase(BaseModel):
    """Base response schema."""
    generated_response: str
    response_type: str = "ai_generated"
    confidence_score: Optional[float] = None
    context_used: Optional[Dict[str, Any]] = None


class ResponseCreate(ResponseBase):
    """Schema for creating a new response."""
    email_id: int


class ResponseUpdate(BaseModel):
    """Schema for updating a response."""
    generated_response: Optional[str] = None
    is_approved: Optional[bool] = None
    is_sent: Optional[bool] = None


class ResponseResponse(ResponseBase):
    """Schema for response response."""
    id: int
    email_id: int
    is_approved: bool = False
    is_sent: bool = False
    sent_timestamp: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class AnalyticsResponse(BaseModel):
    """Schema for analytics response."""
    date: datetime
    total_received: int
    total_processed: int
    total_resolved: int
    total_pending: int
    positive_sentiment: int
    negative_sentiment: int
    neutral_sentiment: int
    high_priority: int
    medium_priority: int
    low_priority: int
    avg_response_time_minutes: float
    total_responses_sent: int
    ai_generated_responses: int
    manual_responses: int
    processing_accuracy: float
    customer_satisfaction: float
    
    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    """Schema for dashboard statistics."""
    total_emails: int
    unread_emails: int
    urgent_emails: int
    pending_responses: int
    today_received: int
    today_resolved: int
    avg_response_time: float
    sentiment_distribution: Dict[str, int]
    priority_distribution: Dict[str, int]
    recent_emails: List[EmailResponse]


class EmailProcessingRequest(BaseModel):
    """Schema for email processing request."""
    email_ids: List[int]
    force_reprocess: bool = False


class EmailProcessingResponse(BaseModel):
    """Schema for email processing response."""
    processed_count: int
    failed_count: int
    errors: List[str] = []
    results: List[Dict[str, Any]] = []
