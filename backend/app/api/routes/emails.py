"""
Email management routes for fetching, processing, and managing emails.
"""
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, and_, or_
from datetime import datetime, timedelta

from app.api.dependencies import get_db, get_current_user
from app.models.email import Email, Response, User
from app.schemas.email import (
    EmailResponse, 
    EmailListResponse, 
    EmailFilter,
    ResponseCreate,
    ResponseResponse,
    EmailProcessingRequest,
    EmailProcessingResponse,
    DashboardStats
)
from app.services.email_service import EmailService
from app.services.llm_service import GeminiService
from app.services.sentiment_service import SentimentService
from app.services.priority_service import PriorityService

router = APIRouter(prefix="/emails", tags=["emails"])


@router.get("/fetch")
async def fetch_emails(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Fetch new emails from Gmail."""
    if not current_user.gmail_credentials:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gmail not connected"
        )
    
    try:
        email_service = EmailService(current_user.gmail_credentials)
        if not email_service.is_connected():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Gmail service not available"
            )
        
        # Fetch emails from Gmail
        emails_data = await email_service.fetch_emails()
        
        # Process and store emails
        processed_count = 0
        for email_data in emails_data:
            # Check if email already exists
            existing_email = db.query(Email).filter(
                Email.gmail_id == email_data['gmail_id']
            ).first()
            
            if not existing_email:
                # Create new email record
                email = Email(
                    gmail_id=email_data['gmail_id'],
                    sender=email_data['sender'],
                    sender_email=email_data['sender_email'],
                    subject=email_data['subject'],
                    body=email_data['body'],
                    timestamp=email_data['timestamp']
                )
                
                db.add(email)
                db.commit()
                db.refresh(email)
                processed_count += 1
        
        return {
            "message": f"Fetched {len(emails_data)} emails, processed {processed_count} new emails",
            "total_fetched": len(emails_data),
            "new_processed": processed_count
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch emails: {str(e)}"
        )


@router.get("/list", response_model=EmailListResponse)
async def list_emails(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    sentiment: Optional[str] = Query(None),
    priority_min: Optional[int] = Query(None),
    priority_max: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """List emails with filtering and pagination."""
    # Build query
    query = db.query(Email)
    
    # Apply filters
    if status:
        query = query.filter(Email.status == status)
    
    if sentiment:
        query = query.filter(Email.sentiment == sentiment)
    
    if priority_min is not None:
        query = query.filter(Email.priority >= priority_min)
    
    if priority_max is not None:
        query = query.filter(Email.priority <= priority_max)
    
    if search:
        search_filter = or_(
            Email.subject.ilike(f"%{search}%"),
            Email.body.ilike(f"%{search}%"),
            Email.sender.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)
    
    # Get total count
    total = query.count()
    
    # Apply pagination and ordering
    emails = query.order_by(desc(Email.timestamp)).offset((page - 1) * limit).limit(limit).all()
    
    # Convert to response format
    email_responses = []
    for email in emails:
        email_responses.append(EmailResponse(
            id=email.id,
            gmail_id=email.gmail_id,
            sender=email.sender,
            sender_email=email.sender_email,
            subject=email.subject,
            body=email.body,
            timestamp=email.timestamp,
            received_at=email.received_at,
            sentiment=email.sentiment,
            sentiment_confidence=email.sentiment_confidence,
            priority=email.priority,
            priority_reason=email.priority_reason,
            status=email.status,
            is_read=email.is_read,
            response_generated=email.response_generated,
            issue_type=email.issue_type,
            urgency_indicators=email.urgency_indicators.split(',') if email.urgency_indicators else None,
            product_mentions=email.product_mentions.split(',') if email.product_mentions else None,
            contact_details=email.contact_details
        ))
    
    total_pages = (total + limit - 1) // limit
    
    return EmailListResponse(
        emails=email_responses,
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages
    )


@router.get("/{email_id}", response_model=EmailResponse)
async def get_email(
    email_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Get a specific email by ID."""
    email = db.query(Email).filter(Email.id == email_id).first()
    
    if not email:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email not found"
        )
    
    return EmailResponse(
        id=email.id,
        gmail_id=email.gmail_id,
        sender=email.sender,
        sender_email=email.sender_email,
        subject=email.subject,
        body=email.body,
        timestamp=email.timestamp,
        received_at=email.received_at,
        sentiment=email.sentiment,
        sentiment_confidence=email.sentiment_confidence,
        priority=email.priority,
        priority_reason=email.priority_reason,
        status=email.status,
        is_read=email.is_read,
        response_generated=email.response_generated,
        issue_type=email.issue_type,
        urgency_indicators=email.urgency_indicators.split(',') if email.urgency_indicators else None,
        product_mentions=email.product_mentions.split(',') if email.product_mentions else None,
        contact_details=email.contact_details
    )


@router.post("/{email_id}/analyze")
async def analyze_email(
    email_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Analyze email for sentiment, priority, and information extraction."""
    email = db.query(Email).filter(Email.id == email_id).first()
    
    if not email:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email not found"
        )
    
    try:
        # Initialize services
        llm_service = GeminiService()
        sentiment_service = SentimentService()
        priority_service = PriorityService()
        
        if not llm_service.is_available():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI services not available"
            )
        
        # Perform sentiment analysis
        sentiment_data = await llm_service.analyze_sentiment(email.body)
        
        # Perform priority analysis
        priority_data = await llm_service.determine_priority(email.body, sentiment_data)
        
        # Extract information
        extracted_info = await llm_service.extract_information(email.body)
        
        # Update email record
        email.sentiment = sentiment_data['sentiment']
        email.sentiment_confidence = sentiment_data['confidence']
        email.priority = priority_data['priority_score']
        email.priority_reason = priority_data['reasoning']
        email.issue_type = extracted_info['issue_type']
        email.urgency_indicators = ','.join(extracted_info['urgency_indicators'])
        email.product_mentions = ','.join(extracted_info['product_mentions'])
        email.contact_details = str(extracted_info['contact_details'])
        email.status = 'analyzed'
        
        db.commit()
        
        return {
            "message": "Email analyzed successfully",
            "sentiment": sentiment_data,
            "priority": priority_data,
            "extracted_info": extracted_info
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze email: {str(e)}"
        )


@router.post("/{email_id}/generate-response", response_model=ResponseResponse)
async def generate_response(
    email_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Generate AI response for an email."""
    email = db.query(Email).filter(Email.id == email_id).first()
    
    if not email:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email not found"
        )
    
    try:
        llm_service = GeminiService()
        
        if not llm_service.is_available():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI service not available"
            )
        
        # Convert email to response format
        email_response = EmailResponse(
            id=email.id,
            gmail_id=email.gmail_id,
            sender=email.sender,
            sender_email=email.sender_email,
            subject=email.subject,
            body=email.body,
            timestamp=email.timestamp,
            received_at=email.received_at,
            sentiment=email.sentiment,
            sentiment_confidence=email.sentiment_confidence,
            priority=email.priority,
            priority_reason=email.priority_reason,
            status=email.status,
            is_read=email.is_read,
            response_generated=email.response_generated,
            issue_type=email.issue_type,
            urgency_indicators=email.urgency_indicators.split(',') if email.urgency_indicators else None,
            product_mentions=email.product_mentions.split(',') if email.product_mentions else None,
            contact_details=email.contact_details
        )
        
        # Generate response
        response_data = await llm_service.generate_response(email_response)
        
        # Create response record
        response = Response(
            email_id=email_id,
            generated_response=response_data['response'],
            response_type='ai_generated',
            confidence_score=response_data['confidence'],
            context_used=str(response_data.get('context_used', {}))
        )
        
        db.add(response)
        email.response_generated = True
        email.status = 'response_generated'
        db.commit()
        db.refresh(response)
        
        return ResponseResponse(
            id=response.id,
            email_id=response.email_id,
            generated_response=response.generated_response,
            response_type=response.response_type,
            confidence_score=response.confidence_score,
            context_used=response.context_used,
            is_approved=response.is_approved,
            is_sent=response.is_sent,
            sent_timestamp=response.sent_timestamp,
            created_at=response.created_at,
            updated_at=response.updated_at
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate response: {str(e)}"
        )


@router.post("/{email_id}/send-response")
async def send_response(
    email_id: int,
    response_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Send a generated response via Gmail."""
    email = db.query(Email).filter(Email.id == email_id).first()
    response = db.query(Response).filter(Response.id == response_id).first()
    
    if not email or not response:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email or response not found"
        )
    
    if not current_user.gmail_credentials:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gmail not connected"
        )
    
    try:
        email_service = EmailService(current_user.gmail_credentials)
        
        # Send email
        success = await email_service.send_email(
            to=email.sender_email,
            subject=f"Re: {email.subject}",
            body=response.generated_response,
            reply_to_message_id=email.gmail_id
        )
        
        if success:
            # Update response status
            response.is_sent = True
            response.sent_timestamp = datetime.utcnow()
            email.status = 'responded'
            db.commit()
            
            return {"message": "Response sent successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to send email"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send response: {str(e)}"
        )


@router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Get dashboard statistics."""
    try:
        # Get basic counts
        total_emails = db.query(Email).count()
        unread_emails = db.query(Email).filter(Email.is_read == False).count()
        urgent_emails = db.query(Email).filter(Email.priority >= 80).count()
        pending_responses = db.query(Email).filter(Email.status == 'new').count()
        
        # Today's stats
        today = datetime.utcnow().date()
        today_received = db.query(Email).filter(
            Email.received_at >= today
        ).count()
        today_resolved = db.query(Email).filter(
            Email.status == 'resolved',
            Email.received_at >= today
        ).count()
        
        # Average response time
        resolved_emails = db.query(Email).filter(Email.status == 'resolved').all()
        if resolved_emails:
            total_time = sum(
                (email.received_at - email.timestamp).total_seconds() / 60
                for email in resolved_emails
            )
            avg_response_time = total_time / len(resolved_emails)
        else:
            avg_response_time = 0.0
        
        # Sentiment distribution
        sentiment_counts = db.query(Email.sentiment, db.func.count(Email.id)).group_by(Email.sentiment).all()
        sentiment_distribution = {sentiment or 'unknown': count for sentiment, count in sentiment_counts}
        
        # Priority distribution
        priority_counts = db.query(Email.priority, db.func.count(Email.id)).group_by(Email.priority).all()
        priority_distribution = {
            'high': sum(count for priority, count in priority_counts if priority >= 60),
            'medium': sum(count for priority, count in priority_counts if 40 <= priority < 60),
            'low': sum(count for priority, count in priority_counts if priority < 40)
        }
        
        # Recent emails
        recent_emails = db.query(Email).order_by(desc(Email.timestamp)).limit(5).all()
        recent_email_responses = []
        for email in recent_emails:
            recent_email_responses.append(EmailResponse(
                id=email.id,
                gmail_id=email.gmail_id,
                sender=email.sender,
                sender_email=email.sender_email,
                subject=email.subject,
                body=email.body,
                timestamp=email.timestamp,
                received_at=email.received_at,
                sentiment=email.sentiment,
                sentiment_confidence=email.sentiment_confidence,
                priority=email.priority,
                priority_reason=email.priority_reason,
                status=email.status,
                is_read=email.is_read,
                response_generated=email.response_generated,
                issue_type=email.issue_type,
                urgency_indicators=email.urgency_indicators.split(',') if email.urgency_indicators else None,
                product_mentions=email.product_mentions.split(',') if email.product_mentions else None,
                contact_details=email.contact_details
            ))
        
        return DashboardStats(
            total_emails=total_emails,
            unread_emails=unread_emails,
            urgent_emails=urgent_emails,
            pending_responses=pending_responses,
            today_received=today_received,
            today_resolved=today_resolved,
            avg_response_time=round(avg_response_time, 2),
            sentiment_distribution=sentiment_distribution,
            priority_distribution=priority_distribution,
            recent_emails=recent_email_responses
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dashboard stats: {str(e)}"
        )
