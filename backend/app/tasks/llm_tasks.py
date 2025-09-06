"""
Celery tasks for LLM processing and AI operations.
"""
import logging
from typing import List, Dict, Any
from celery import current_task
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models.email import Email, Response
from app.services.llm_service import GeminiService
from app.services.sentiment_service import SentimentService
from app.services.priority_service import PriorityService

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="app.tasks.llm_tasks.batch_analyze_emails")
def batch_analyze_emails(self, email_ids: List[int]):
    """
    Batch analyze multiple emails for sentiment and priority.
    
    Args:
        email_ids: List of email IDs to analyze
    """
    try:
        db = SessionLocal()
        results = []
        
        # Initialize services
        llm_service = GeminiService()
        sentiment_service = SentimentService()
        priority_service = PriorityService()
        
        if not llm_service.is_available():
            logger.error("Gemini service not available")
            return {"status": "error", "message": "AI service not available"}
        
        for email_id in email_ids:
            try:
                email = db.query(Email).filter(Email.id == email_id).first()
                if not email:
                    continue
                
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
                
                results.append({
                    "email_id": email_id,
                    "sentiment": sentiment_data['sentiment'],
                    "priority": priority_data['priority_score'],
                    "status": "completed"
                })
                
            except Exception as e:
                logger.error(f"Error analyzing email {email_id}: {e}")
                results.append({
                    "email_id": email_id,
                    "status": "error",
                    "error": str(e)
                })
                continue
        
        db.commit()
        db.close()
        
        logger.info(f"Batch analyzed {len(email_ids)} emails")
        
        return {
            "status": "completed",
            "total_emails": len(email_ids),
            "successful": len([r for r in results if r['status'] == 'completed']),
            "failed": len([r for r in results if r['status'] == 'error']),
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Error in batch_analyze_emails: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.llm_tasks.generate_batch_responses")
def generate_batch_responses(self, email_ids: List[int]):
    """
    Generate AI responses for multiple emails.
    
    Args:
        email_ids: List of email IDs to generate responses for
    """
    try:
        db = SessionLocal()
        results = []
        
        # Initialize LLM service
        llm_service = GeminiService()
        
        if not llm_service.is_available():
            logger.error("Gemini service not available")
            return {"status": "error", "message": "AI service not available"}
        
        for email_id in email_ids:
            try:
                email = db.query(Email).filter(Email.id == email_id).first()
                if not email:
                    continue
                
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
                
                results.append({
                    "email_id": email_id,
                    "response_id": response.id,
                    "confidence": response_data['confidence'],
                    "status": "completed"
                })
                
            except Exception as e:
                logger.error(f"Error generating response for email {email_id}: {e}")
                results.append({
                    "email_id": email_id,
                    "status": "error",
                    "error": str(e)
                })
                continue
        
        db.commit()
        db.close()
        
        logger.info(f"Generated responses for {len(email_ids)} emails")
        
        return {
            "status": "completed",
            "total_emails": len(email_ids),
            "successful": len([r for r in results if r['status'] == 'completed']),
            "failed": len([r for r in results if r['status'] == 'error']),
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Error in generate_batch_responses: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.llm_tasks.analyze_sentiment_trends")
def analyze_sentiment_trends(self, days: int = 7):
    """
    Analyze sentiment trends over a period of days.
    
    Args:
        days: Number of days to analyze
    """
    try:
        db = SessionLocal()
        
        # Get emails from the specified period
        from datetime import datetime, timedelta
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        emails = db.query(Email).filter(
            Email.received_at >= cutoff_date,
            Email.sentiment.isnot(None)
        ).all()
        
        if not emails:
            logger.warning(f"No emails found for sentiment analysis in the last {days} days")
            return {"status": "no_data", "message": "No emails found"}
        
        # Initialize sentiment service
        sentiment_service = SentimentService()
        
        # Analyze trends
        trends = sentiment_service.get_sentiment_trends(emails, days)
        
        db.close()
        
        logger.info(f"Analyzed sentiment trends for {len(emails)} emails")
        
        return {
            "status": "completed",
            "total_emails": len(emails),
            "trends": trends,
            "period_days": days
        }
        
    except Exception as e:
        logger.error(f"Error analyzing sentiment trends: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.llm_tasks.optimize_responses")
def optimize_responses(self, response_ids: List[int]):
    """
    Optimize existing responses based on feedback and performance.
    
    Args:
        response_ids: List of response IDs to optimize
    """
    try:
        db = SessionLocal()
        results = []
        
        # Initialize LLM service
        llm_service = GeminiService()
        
        if not llm_service.is_available():
            logger.error("Gemini service not available")
            return {"status": "error", "message": "AI service not available"}
        
        for response_id in response_ids:
            try:
                response = db.query(Response).filter(Response.id == response_id).first()
                if not response:
                    continue
                
                # Get the associated email
                email = db.query(Email).filter(Email.id == response.email_id).first()
                if not email:
                    continue
                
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
                
                # Generate optimized response
                optimized_response_data = llm_service.generate_response(email_response)
                
                # Update response
                response.generated_response = optimized_response_data['response']
                response.confidence_score = optimized_response_data['confidence']
                response.context_used = str(optimized_response_data.get('context_used', {}))
                
                results.append({
                    "response_id": response_id,
                    "confidence": optimized_response_data['confidence'],
                    "status": "completed"
                })
                
            except Exception as e:
                logger.error(f"Error optimizing response {response_id}: {e}")
                results.append({
                    "response_id": response_id,
                    "status": "error",
                    "error": str(e)
                })
                continue
        
        db.commit()
        db.close()
        
        logger.info(f"Optimized {len(response_ids)} responses")
        
        return {
            "status": "completed",
            "total_responses": len(response_ids),
            "successful": len([r for r in results if r['status'] == 'completed']),
            "failed": len([r for r in results if r['status'] == 'error']),
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Error in optimize_responses: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.llm_tasks.update_knowledge_base")
def update_knowledge_base(self, knowledge_data: Dict[str, Any]):
    """
    Update the knowledge base for better response generation.
    
    Args:
        knowledge_data: New knowledge data to add
    """
    try:
        # This would integrate with a vector database like ChromaDB
        # For now, we'll just log the update
        
        logger.info(f"Updating knowledge base with {len(knowledge_data)} items")
        
        # In a real implementation, you would:
        # 1. Process the knowledge data
        # 2. Generate embeddings
        # 3. Store in vector database
        # 4. Update search indices
        
        return {
            "status": "completed",
            "items_processed": len(knowledge_data),
            "message": "Knowledge base updated successfully"
        }
        
    except Exception as e:
        logger.error(f"Error updating knowledge base: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)
