"""
Celery tasks for email processing and management.
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
from celery import current_task
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models.email import Email, User
from app.services.email_service import EmailService
from app.services.llm_service import GeminiService
from app.services.sentiment_service import SentimentService
from app.services.priority_service import PriorityService

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="app.tasks.email_tasks.fetch_and_process_emails")
def fetch_and_process_emails(self, user_id: int = None):
    """
    Fetch emails from Gmail and process them with AI analysis.
    
    Args:
        user_id: Specific user ID to process emails for (None for all users)
    """
    try:
        db = SessionLocal()
        
        # Get users to process
        if user_id:
            users = db.query(User).filter(User.id == user_id, User.is_active == True).all()
        else:
            users = db.query(User).filter(User.is_active == True, User.gmail_credentials.isnot(None)).all()
        
        if not users:
            logger.warning("No active users with Gmail credentials found")
            return {"status": "no_users", "processed": 0}
        
        total_processed = 0
        total_errors = 0
        
        for user in users:
            try:
                # Initialize services
                email_service = EmailService(user.gmail_credentials)
                if not email_service.is_connected():
                    logger.warning(f"Gmail not connected for user {user.id}")
                    continue
                
                # Fetch emails
                emails_data = email_service.fetch_emails()
                logger.info(f"Fetched {len(emails_data)} emails for user {user.id}")
                
                # Process each email
                for email_data in emails_data:
                    try:
                        # Check if email already exists
                        existing_email = db.query(Email).filter(
                            Email.gmail_id == email_data['gmail_id']
                        ).first()
                        
                        if existing_email:
                            continue
                        
                        # Create email record
                        email = Email(
                            gmail_id=email_data['gmail_id'],
                            sender=email_data['sender'],
                            sender_email=email_data['sender_email'],
                            subject=email_data['subject'],
                            body=email_data['body'],
                            timestamp=email_data['timestamp'],
                            status='new'
                        )
                        
                        db.add(email)
                        db.commit()
                        db.refresh(email)
                        
                        # Process email with AI
                        process_email_ai.delay(email.id)
                        
                        total_processed += 1
                        
                    except Exception as e:
                        logger.error(f"Error processing email {email_data.get('gmail_id', 'unknown')}: {e}")
                        total_errors += 1
                        continue
                
            except Exception as e:
                logger.error(f"Error processing emails for user {user.id}: {e}")
                total_errors += 1
                continue
        
        db.close()
        
        return {
            "status": "completed",
            "processed": total_processed,
            "errors": total_errors,
            "users_processed": len(users)
        }
        
    except Exception as e:
        logger.error(f"Error in fetch_and_process_emails: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.email_tasks.process_email_ai")
def process_email_ai(self, email_id: int):
    """
    Process a single email with AI analysis.
    
    Args:
        email_id: ID of the email to process
    """
    try:
        db = SessionLocal()
        email = db.query(Email).filter(Email.id == email_id).first()
        
        if not email:
            logger.error(f"Email {email_id} not found")
            return {"status": "error", "message": "Email not found"}
        
        # Initialize AI services
        llm_service = GeminiService()
        sentiment_service = SentimentService()
        priority_service = PriorityService()
        
        if not llm_service.is_available():
            logger.error("Gemini service not available")
            return {"status": "error", "message": "AI service not available"}
        
        # Perform sentiment analysis
        sentiment_data = llm_service.analyze_sentiment(email.body)
        email.sentiment = sentiment_data['sentiment']
        email.sentiment_confidence = sentiment_data['confidence']
        
        # Perform priority analysis
        priority_data = llm_service.determine_priority(email.body, sentiment_data)
        email.priority = priority_data['priority_score']
        email.priority_reason = priority_data['reasoning']
        
        # Extract information
        extracted_info = llm_service.extract_information(email.body)
        email.issue_type = extracted_info['issue_type']
        email.urgency_indicators = ','.join(extracted_info['urgency_indicators'])
        email.product_mentions = ','.join(extracted_info['product_mentions'])
        email.contact_details = str(extracted_info['contact_details'])
        
        # Update status
        email.status = 'analyzed'
        
        db.commit()
        db.close()
        
        logger.info(f"Successfully processed email {email_id}")
        
        # Add to priority queue
        add_to_priority_queue.delay(email_id)
        
        return {
            "status": "completed",
            "email_id": email_id,
            "sentiment": sentiment_data['sentiment'],
            "priority": priority_data['priority_score']
        }
        
    except Exception as e:
        logger.error(f"Error processing email {email_id}: {e}")
        raise self.retry(exc=e, countdown=30, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.email_tasks.generate_response")
def generate_response(self, email_id: int, user_id: int):
    """
    Generate AI response for an email.
    
    Args:
        email_id: ID of the email
        user_id: ID of the user generating the response
    """
    try:
        db = SessionLocal()
        email = db.query(Email).filter(Email.id == email_id).first()
        user = db.query(User).filter(User.id == user_id).first()
        
        if not email or not user:
            logger.error(f"Email {email_id} or user {user_id} not found")
            return {"status": "error", "message": "Email or user not found"}
        
        # Initialize LLM service
        llm_service = GeminiService()
        
        if not llm_service.is_available():
            logger.error("Gemini service not available")
            return {"status": "error", "message": "AI service not available"}
        
        # Convert email to response format
        from app.schemas.email import EmailResponse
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
        response_data = llm_service.generate_response(email_response)
        
        # Create response record
        from app.models.email import Response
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
        db.close()
        
        logger.info(f"Successfully generated response for email {email_id}")
        
        return {
            "status": "completed",
            "email_id": email_id,
            "response_id": response.id,
            "confidence": response_data['confidence']
        }
        
    except Exception as e:
        logger.error(f"Error generating response for email {email_id}: {e}")
        raise self.retry(exc=e, countdown=30, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.email_tasks.add_to_priority_queue")
def add_to_priority_queue(self, email_id: int):
    """
    Add email to priority queue for processing.
    
    Args:
        email_id: ID of the email to add
    """
    try:
        db = SessionLocal()
        email = db.query(Email).filter(Email.id == email_id).first()
        
        if not email:
            logger.error(f"Email {email_id} not found")
            return {"status": "error", "message": "Email not found"}
        
        # Initialize priority service
        priority_service = PriorityService()
        
        # Calculate priority
        priority_data = priority_service.calculate_priority(
            email.sentiment or 'neutral',
            email.priority or 0,
            email.body
        )
        
        # Add to queue
        priority_service.add_to_queue(email_id, priority_data['priority_score'])
        
        db.close()
        
        logger.info(f"Added email {email_id} to priority queue")
        
        return {
            "status": "completed",
            "email_id": email_id,
            "priority_score": priority_data['priority_score']
        }
        
    except Exception as e:
        logger.error(f"Error adding email {email_id} to priority queue: {e}")
        raise self.retry(exc=e, countdown=30, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.email_tasks.cleanup_old_emails")
def cleanup_old_emails(self, days_old: int = 90):
    """
    Clean up old emails and responses.
    
    Args:
        days_old: Number of days old to consider for cleanup
    """
    try:
        db = SessionLocal()
        cutoff_date = datetime.utcnow() - timedelta(days=days_old)
        
        # Count emails to be deleted
        old_emails = db.query(Email).filter(
            Email.received_at < cutoff_date,
            Email.status == 'resolved'
        ).count()
        
        # Delete old resolved emails
        deleted_emails = db.query(Email).filter(
            Email.received_at < cutoff_date,
            Email.status == 'resolved'
        ).delete()
        
        db.commit()
        db.close()
        
        logger.info(f"Cleaned up {deleted_emails} old emails")
        
        return {
            "status": "completed",
            "deleted_emails": deleted_emails,
            "cutoff_date": cutoff_date.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error cleaning up old emails: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.email_tasks.send_response")
def send_response(self, email_id: int, response_id: int, user_id: int):
    """
    Send a generated response via Gmail.
    
    Args:
        email_id: ID of the email
        response_id: ID of the response to send
        user_id: ID of the user sending the response
    """
    try:
        db = SessionLocal()
        email = db.query(Email).filter(Email.id == email_id).first()
        response = db.query(Response).filter(Response.id == response_id).first()
        user = db.query(User).filter(User.id == user_id).first()
        
        if not email or not response or not user:
            logger.error(f"Email {email_id}, response {response_id}, or user {user_id} not found")
            return {"status": "error", "message": "Email, response, or user not found"}
        
        # Initialize email service
        email_service = EmailService(user.gmail_credentials)
        
        if not email_service.is_connected():
            logger.error(f"Gmail not connected for user {user_id}")
            return {"status": "error", "message": "Gmail not connected"}
        
        # Send email
        success = email_service.send_email(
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
            
            logger.info(f"Successfully sent response {response_id} for email {email_id}")
            
            return {
                "status": "completed",
                "email_id": email_id,
                "response_id": response_id
            }
        else:
            logger.error(f"Failed to send response {response_id} for email {email_id}")
            return {"status": "error", "message": "Failed to send email"}
        
    except Exception as e:
        logger.error(f"Error sending response {response_id} for email {email_id}: {e}")
        raise self.retry(exc=e, countdown=30, max_retries=3)
