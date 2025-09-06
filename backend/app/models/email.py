"""
Email database model.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Email(Base):
    """Email model for storing processed emails."""
    
    __tablename__ = "emails"
    
    id = Column(Integer, primary_key=True, index=True)
    gmail_id = Column(String(255), unique=True, index=True, nullable=False)
    sender = Column(String(255), nullable=False)
    sender_email = Column(String(255), nullable=False)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    received_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # AI Analysis Results
    sentiment = Column(String(50), nullable=True)  # positive, negative, neutral
    sentiment_confidence = Column(Float, nullable=True)
    priority = Column(Integer, default=0)  # 0-100 scale
    priority_reason = Column(Text, nullable=True)
    
    # Processing Status
    status = Column(String(50), default="new")  # new, processing, responded, resolved
    is_read = Column(Boolean, default=False)
    response_generated = Column(Boolean, default=False)
    
    # Extracted Information
    issue_type = Column(String(100), nullable=True)
    urgency_indicators = Column(Text, nullable=True)  # JSON string
    product_mentions = Column(Text, nullable=True)  # JSON string
    contact_details = Column(Text, nullable=True)  # JSON string
    
    # Relationships
    responses = relationship("Response", back_populates="email", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Email(id={self.id}, sender='{self.sender}', subject='{self.subject[:50]}...')>"


class Response(Base):
    """Response model for storing AI-generated responses."""
    
    __tablename__ = "responses"
    
    id = Column(Integer, primary_key=True, index=True)
    email_id = Column(Integer, ForeignKey("emails.id"), nullable=False)
    generated_response = Column(Text, nullable=False)
    is_approved = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)
    sent_timestamp = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Response metadata
    response_type = Column(String(50), default="ai_generated")  # ai_generated, manual, template
    confidence_score = Column(Float, nullable=True)
    context_used = Column(Text, nullable=True)  # JSON string of context used
    
    # Relationships
    email = relationship("Email", back_populates="responses")
    
    def __repr__(self):
        return f"<Response(id={self.id}, email_id={self.email_id}, approved={self.is_approved})>"


class Analytics(Base):
    """Analytics model for storing daily metrics."""
    
    __tablename__ = "analytics"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime(timezone=True), nullable=False, index=True)
    
    # Email counts
    total_received = Column(Integer, default=0)
    total_processed = Column(Integer, default=0)
    total_resolved = Column(Integer, default=0)
    total_pending = Column(Integer, default=0)
    
    # Sentiment breakdown
    positive_sentiment = Column(Integer, default=0)
    negative_sentiment = Column(Integer, default=0)
    neutral_sentiment = Column(Integer, default=0)
    
    # Priority breakdown
    high_priority = Column(Integer, default=0)
    medium_priority = Column(Integer, default=0)
    low_priority = Column(Integer, default=0)
    
    # Response metrics
    avg_response_time_minutes = Column(Float, default=0.0)
    total_responses_sent = Column(Integer, default=0)
    ai_generated_responses = Column(Integer, default=0)
    manual_responses = Column(Integer, default=0)
    
    # Performance metrics
    processing_accuracy = Column(Float, default=0.0)
    customer_satisfaction = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Analytics(date={self.date}, received={self.total_received}, resolved={self.total_resolved})>"


class User(Base):
    """User model for authentication and user management."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=True)  # For local auth
    gmail_credentials = Column(Text, nullable=True)  # JSON string of OAuth credentials
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # User preferences
    notification_preferences = Column(Text, nullable=True)  # JSON string
    dashboard_preferences = Column(Text, nullable=True)  # JSON string
    
    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', active={self.is_active})>"
