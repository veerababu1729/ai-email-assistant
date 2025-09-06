"""
Celery tasks for analytics and reporting.
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any
from celery import current_task
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.celery_app import celery_app
from app.database import SessionLocal
from app.models.email import Email, Response, Analytics

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="app.tasks.analytics_tasks.update_daily_analytics")
def update_daily_analytics(self, date: str = None):
    """
    Update daily analytics for a specific date or today.
    
    Args:
        date: Date string in YYYY-MM-DD format (None for today)
    """
    try:
        db = SessionLocal()
        
        if date:
            target_date = datetime.strptime(date, '%Y-%m-%d').date()
        else:
            target_date = datetime.utcnow().date()
        
        # Get or create analytics record for the date
        analytics = db.query(Analytics).filter(
            func.date(Analytics.date) == target_date
        ).first()
        
        if not analytics:
            analytics = Analytics(date=datetime.combine(target_date, datetime.min.time()))
            db.add(analytics)
        
        # Calculate email counts
        start_of_day = datetime.combine(target_date, datetime.min.time())
        end_of_day = datetime.combine(target_date, datetime.max.time())
        
        # Total received
        total_received = db.query(Email).filter(
            and_(
                Email.received_at >= start_of_day,
                Email.received_at <= end_of_day
            )
        ).count()
        
        # Total processed
        total_processed = db.query(Email).filter(
            and_(
                Email.received_at >= start_of_day,
                Email.received_at <= end_of_day,
                Email.status.in_(['analyzed', 'response_generated', 'responded', 'resolved'])
            )
        ).count()
        
        # Total resolved
        total_resolved = db.query(Email).filter(
            and_(
                Email.received_at >= start_of_day,
                Email.received_at <= end_of_day,
                Email.status == 'resolved'
            )
        ).count()
        
        # Total pending
        total_pending = db.query(Email).filter(
            and_(
                Email.received_at >= start_of_day,
                Email.received_at <= end_of_day,
                Email.status.in_(['new', 'analyzed', 'response_generated'])
            )
        ).count()
        
        # Sentiment breakdown
        sentiment_counts = db.query(
            Email.sentiment,
            func.count(Email.id)
        ).filter(
            and_(
                Email.received_at >= start_of_day,
                Email.received_at <= end_of_day,
                Email.sentiment.isnot(None)
            )
        ).group_by(Email.sentiment).all()
        
        positive_sentiment = sum(count for sentiment, count in sentiment_counts if sentiment == 'positive')
        negative_sentiment = sum(count for sentiment, count in sentiment_counts if sentiment == 'negative')
        neutral_sentiment = sum(count for sentiment, count in sentiment_counts if sentiment == 'neutral')
        
        # Priority breakdown
        priority_counts = db.query(
            Email.priority,
            func.count(Email.id)
        ).filter(
            and_(
                Email.received_at >= start_of_day,
                Email.received_at <= end_of_day,
                Email.priority.isnot(None)
            )
        ).group_by(Email.priority).all()
        
        high_priority = sum(count for priority, count in priority_counts if priority >= 60)
        medium_priority = sum(count for priority, count in priority_counts if 40 <= priority < 60)
        low_priority = sum(count for priority, count in priority_counts if priority < 40)
        
        # Response metrics
        responses_sent = db.query(Response).filter(
            and_(
                Response.sent_timestamp >= start_of_day,
                Response.sent_timestamp <= end_of_day,
                Response.is_sent == True
            )
        ).count()
        
        ai_generated_responses = db.query(Response).filter(
            and_(
                Response.created_at >= start_of_day,
                Response.created_at <= end_of_day,
                Response.response_type == 'ai_generated'
            )
        ).count()
        
        manual_responses = db.query(Response).filter(
            and_(
                Response.created_at >= start_of_day,
                Response.created_at <= end_of_day,
                Response.response_type == 'manual'
            )
        ).count()
        
        # Calculate average response time
        resolved_emails = db.query(Email).filter(
            and_(
                Email.received_at >= start_of_day,
                Email.received_at <= end_of_day,
                Email.status == 'resolved'
            )
        ).all()
        
        if resolved_emails:
            total_response_time = sum(
                (email.received_at - email.timestamp).total_seconds() / 60
                for email in resolved_emails
            )
            avg_response_time = total_response_time / len(resolved_emails)
        else:
            avg_response_time = 0.0
        
        # Update analytics record
        analytics.total_received = total_received
        analytics.total_processed = total_processed
        analytics.total_resolved = total_resolved
        analytics.total_pending = total_pending
        analytics.positive_sentiment = positive_sentiment
        analytics.negative_sentiment = negative_sentiment
        analytics.neutral_sentiment = neutral_sentiment
        analytics.high_priority = high_priority
        analytics.medium_priority = medium_priority
        analytics.low_priority = low_priority
        analytics.avg_response_time_minutes = avg_response_time
        analytics.total_responses_sent = responses_sent
        analytics.ai_generated_responses = ai_generated_responses
        analytics.manual_responses = manual_responses
        
        # Calculate processing accuracy (simplified)
        if total_processed > 0:
            analytics.processing_accuracy = (total_resolved / total_processed) * 100
        else:
            analytics.processing_accuracy = 0.0
        
        # Calculate customer satisfaction (simplified)
        if total_resolved > 0:
            satisfaction_score = (positive_sentiment / total_resolved) * 100
            analytics.customer_satisfaction = min(satisfaction_score, 100.0)
        else:
            analytics.customer_satisfaction = 0.0
        
        db.commit()
        db.close()
        
        logger.info(f"Updated daily analytics for {target_date}")
        
        return {
            "status": "completed",
            "date": target_date.isoformat(),
            "total_received": total_received,
            "total_processed": total_processed,
            "total_resolved": total_resolved,
            "avg_response_time": avg_response_time
        }
        
    except Exception as e:
        logger.error(f"Error updating daily analytics: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.analytics_tasks.generate_weekly_report")
def generate_weekly_report(self, week_start_date: str = None):
    """
    Generate a weekly analytics report.
    
    Args:
        week_start_date: Start date of the week in YYYY-MM-DD format
    """
    try:
        db = SessionLocal()
        
        if week_start_date:
            start_date = datetime.strptime(week_start_date, '%Y-%m-%d').date()
        else:
            # Get start of current week (Monday)
            today = datetime.utcnow().date()
            start_date = today - timedelta(days=today.weekday())
        
        end_date = start_date + timedelta(days=6)
        
        # Get analytics for the week
        weekly_analytics = db.query(Analytics).filter(
            and_(
                func.date(Analytics.date) >= start_date,
                func.date(Analytics.date) <= end_date
            )
        ).all()
        
        if not weekly_analytics:
            logger.warning(f"No analytics data found for week {start_date} to {end_date}")
            return {"status": "no_data", "message": "No analytics data found"}
        
        # Aggregate weekly data
        total_received = sum(a.total_received for a in weekly_analytics)
        total_processed = sum(a.total_processed for a in weekly_analytics)
        total_resolved = sum(a.total_resolved for a in weekly_analytics)
        total_pending = sum(a.total_pending for a in weekly_analytics)
        
        positive_sentiment = sum(a.positive_sentiment for a in weekly_analytics)
        negative_sentiment = sum(a.negative_sentiment for a in weekly_analytics)
        neutral_sentiment = sum(a.neutral_sentiment for a in weekly_analytics)
        
        high_priority = sum(a.high_priority for a in weekly_analytics)
        medium_priority = sum(a.medium_priority for a in weekly_analytics)
        low_priority = sum(a.low_priority for a in weekly_analytics)
        
        total_responses_sent = sum(a.total_responses_sent for a in weekly_analytics)
        ai_generated_responses = sum(a.ai_generated_responses for a in weekly_analytics)
        manual_responses = sum(a.manual_responses for a in weekly_analytics)
        
        # Calculate averages
        avg_response_time = sum(a.avg_response_time_minutes for a in weekly_analytics) / len(weekly_analytics)
        avg_processing_accuracy = sum(a.processing_accuracy for a in weekly_analytics) / len(weekly_analytics)
        avg_customer_satisfaction = sum(a.customer_satisfaction for a in weekly_analytics) / len(weekly_analytics)
        
        db.close()
        
        report = {
            "status": "completed",
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "days": len(weekly_analytics)
            },
            "summary": {
                "total_received": total_received,
                "total_processed": total_processed,
                "total_resolved": total_resolved,
                "total_pending": total_pending,
                "resolution_rate": (total_resolved / total_received * 100) if total_received > 0 else 0
            },
            "sentiment": {
                "positive": positive_sentiment,
                "negative": negative_sentiment,
                "neutral": neutral_sentiment,
                "positive_ratio": (positive_sentiment / total_received * 100) if total_received > 0 else 0
            },
            "priority": {
                "high": high_priority,
                "medium": medium_priority,
                "low": low_priority,
                "urgent_ratio": (high_priority / total_received * 100) if total_received > 0 else 0
            },
            "responses": {
                "total_sent": total_responses_sent,
                "ai_generated": ai_generated_responses,
                "manual": manual_responses,
                "ai_ratio": (ai_generated_responses / total_responses_sent * 100) if total_responses_sent > 0 else 0
            },
            "performance": {
                "avg_response_time_minutes": avg_response_time,
                "processing_accuracy": avg_processing_accuracy,
                "customer_satisfaction": avg_customer_satisfaction
            }
        }
        
        logger.info(f"Generated weekly report for {start_date} to {end_date}")
        
        return report
        
    except Exception as e:
        logger.error(f"Error generating weekly report: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(bind=True, name="app.tasks.analytics_tasks.generate_monthly_report")
def generate_monthly_report(self, month: int = None, year: int = None):
    """
    Generate a monthly analytics report.
    
    Args:
        month: Month number (1-12)
        year: Year
    """
    try:
        db = SessionLocal()
        
        if month and year:
            start_date = datetime(year, month, 1).date()
            if month == 12:
                end_date = datetime(year + 1, 1, 1).date() - timedelta(days=1)
            else:
                end_date = datetime(year, month + 1, 1).date() - timedelta(days=1)
        else:
            # Current month
            now = datetime.utcnow()
            start_date = datetime(now.year, now.month, 1).date()
            if now.month == 12:
                end_date = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
            else:
                end_date = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
        
        # Get analytics for the month
        monthly_analytics = db.query(Analytics).filter(
            and_(
                func.date(Analytics.date) >= start_date,
                func.date(Analytics.date) <= end_date
            )
        ).all()
        
        if not monthly_analytics:
            logger.warning(f"No analytics data found for month {month}/{year}")
            return {"status": "no_data", "message": "No analytics data found"}
        
        # Aggregate monthly data
        total_received = sum(a.total_received for a in monthly_analytics)
        total_processed = sum(a.total_processed for a in monthly_analytics)
        total_resolved = sum(a.total_resolved for a in monthly_analytics)
        total_pending = sum(a.total_pending for a in monthly_analytics)
        
        positive_sentiment = sum(a.positive_sentiment for a in monthly_analytics)
        negative_sentiment = sum(a.negative_sentiment for a in monthly_analytics)
        neutral_sentiment = sum(a.neutral_sentiment for a in monthly_analytics)
        
        high_priority = sum(a.high_priority for a in monthly_analytics)
        medium_priority = sum(a.medium_priority for a in monthly_analytics)
        low_priority = sum(a.low_priority for a in monthly_analytics)
        
        total_responses_sent = sum(a.total_responses_sent for a in monthly_analytics)
        ai_generated_responses = sum(a.ai_generated_responses for a in monthly_analytics)
        manual_responses = sum(a.manual_responses for a in monthly_analytics)
        
        # Calculate averages
        avg_response_time = sum(a.avg_response_time_minutes for a in monthly_analytics) / len(monthly_analytics)
        avg_processing_accuracy = sum(a.processing_accuracy for a in monthly_analytics) / len(monthly_analytics)
        avg_customer_satisfaction = sum(a.customer_satisfaction for a in monthly_analytics) / len(monthly_analytics)
        
        db.close()
        
        report = {
            "status": "completed",
            "period": {
                "month": month or datetime.utcnow().month,
                "year": year or datetime.utcnow().year,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "days": len(monthly_analytics)
            },
            "summary": {
                "total_received": total_received,
                "total_processed": total_processed,
                "total_resolved": total_resolved,
                "total_pending": total_pending,
                "resolution_rate": (total_resolved / total_received * 100) if total_received > 0 else 0
            },
            "sentiment": {
                "positive": positive_sentiment,
                "negative": negative_sentiment,
                "neutral": neutral_sentiment,
                "positive_ratio": (positive_sentiment / total_received * 100) if total_received > 0 else 0
            },
            "priority": {
                "high": high_priority,
                "medium": medium_priority,
                "low": low_priority,
                "urgent_ratio": (high_priority / total_received * 100) if total_received > 0 else 0
            },
            "responses": {
                "total_sent": total_responses_sent,
                "ai_generated": ai_generated_responses,
                "manual": manual_responses,
                "ai_ratio": (ai_generated_responses / total_responses_sent * 100) if total_responses_sent > 0 else 0
            },
            "performance": {
                "avg_response_time_minutes": avg_response_time,
                "processing_accuracy": avg_processing_accuracy,
                "customer_satisfaction": avg_customer_satisfaction
            }
        }
        
        logger.info(f"Generated monthly report for {month}/{year}")
        
        return report
        
    except Exception as e:
        logger.error(f"Error generating monthly report: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)
