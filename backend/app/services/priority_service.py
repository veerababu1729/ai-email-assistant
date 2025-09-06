"""
Priority service for email prioritization and queue management.
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from collections import deque
import heapq

from app.models.email import Email
from app.schemas.email import EmailResponse

logger = logging.getLogger(__name__)


class PriorityQueue:
    """Priority queue for managing email processing order."""
    
    def __init__(self):
        """Initialize priority queue."""
        self._queue = []
        self._email_ids = set()
        self._lock = False
    
    def add_email(self, email: EmailResponse, priority_score: int) -> bool:
        """
        Add an email to the priority queue.
        
        Args:
            email: Email object
            priority_score: Priority score (0-100, higher = more urgent)
            
        Returns:
            True if added successfully, False if already exists
        """
        if email.id in self._email_ids:
            logger.warning(f"Email {email.id} already in priority queue")
            return False
        
        # Use negative priority for max-heap behavior
        heapq.heappush(self._queue, (-priority_score, datetime.utcnow(), email))
        self._email_ids.add(email.id)
        
        logger.info(f"Added email {email.id} to priority queue with score {priority_score}")
        return True
    
    def get_next_urgent(self) -> Optional[EmailResponse]:
        """
        Get the next most urgent email from the queue.
        
        Returns:
            Next urgent email or None if queue is empty
        """
        if not self._queue:
            return None
        
        try:
            # Get highest priority email
            priority_score, timestamp, email = heapq.heappop(self._queue)
            self._email_ids.discard(email.id)
            
            logger.info(f"Retrieved email {email.id} from priority queue (score: {-priority_score})")
            return email
            
        except IndexError:
            return None
    
    def reorder_by_priority(self) -> int:
        """
        Reorder the entire queue by priority.
        
        Returns:
            Number of emails reordered
        """
        if not self._queue:
            return 0
        
        # Rebuild the heap
        old_queue = self._queue.copy()
        self._queue = []
        self._email_ids.clear()
        
        reordered_count = 0
        for priority_score, timestamp, email in old_queue:
            heapq.heappush(self._queue, (priority_score, timestamp, email))
            self._email_ids.add(email.id)
            reordered_count += 1
        
        logger.info(f"Reordered {reordered_count} emails in priority queue")
        return reordered_count
    
    def remove_email(self, email_id: int) -> bool:
        """
        Remove an email from the priority queue.
        
        Args:
            email_id: ID of email to remove
            
        Returns:
            True if removed, False if not found
        """
        if email_id not in self._email_ids:
            return False
        
        # Rebuild queue without the specified email
        old_queue = self._queue.copy()
        self._queue = []
        self._email_ids.clear()
        
        removed = False
        for priority_score, timestamp, email in old_queue:
            if email.id != email_id:
                heapq.heappush(self._queue, (priority_score, timestamp, email))
                self._email_ids.add(email.id)
            else:
                removed = True
        
        if removed:
            logger.info(f"Removed email {email_id} from priority queue")
        
        return removed
    
    def get_queue_status(self) -> Dict[str, Any]:
        """
        Get current queue status.
        
        Returns:
            Dictionary with queue statistics
        """
        return {
            "total_emails": len(self._queue),
            "email_ids": list(self._email_ids),
            "highest_priority": -self._queue[0][0] if self._queue else 0,
            "oldest_email": self._queue[0][1] if self._queue else None
        }
    
    def clear(self):
        """Clear the entire priority queue."""
        self._queue.clear()
        self._email_ids.clear()
        logger.info("Priority queue cleared")


class PriorityService:
    """Service for email priority calculation and management."""
    
    def __init__(self):
        """Initialize priority service."""
        self.priority_queue = PriorityQueue()
        
        # Urgent keywords with weights
        self.urgent_keywords = {
            "critical": 15,
            "urgent": 12,
            "immediately": 10,
            "emergency": 15,
            "down": 12,
            "cannot access": 10,
            "broken": 8,
            "not working": 8,
            "error": 6,
            "failed": 6,
            "issue": 5,
            "problem": 5
        }
        
        # Sentiment weights
        self.sentiment_weights = {
            "negative": 20,
            "neutral": 5,
            "positive": 0
        }
        
        # Customer tier weights
        self.customer_tier_weights = {
            "enterprise": 15,
            "premium": 10,
            "basic": 0
        }
        
        logger.info("Priority service initialized")
    
    def calculate_priority(self, email: EmailResponse, sentiment_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Calculate priority score for an email.
        
        Args:
            email: Email object
            sentiment_data: Sentiment analysis results
            
        Returns:
            Dictionary with priority analysis
        """
        score = 0
        reasons = []
        
        # Base score
        score += 10
        reasons.append("Base priority")
        
        # Keyword analysis
        keyword_score = self._analyze_keywords(email.body + " " + email.subject)
        score += keyword_score["score"]
        reasons.extend(keyword_score["reasons"])
        
        # Sentiment analysis
        if sentiment_data:
            sentiment = sentiment_data.get("sentiment", "neutral")
            sentiment_score = self.sentiment_weights.get(sentiment, 5)
            score += sentiment_score
            reasons.append(f"Sentiment: {sentiment} (+{sentiment_score})")
        
        # Customer tier (if available)
        customer_tier = self._determine_customer_tier(email.sender_email)
        tier_score = self.customer_tier_weights.get(customer_tier, 0)
        score += tier_score
        if tier_score > 0:
            reasons.append(f"Customer tier: {customer_tier} (+{tier_score})")
        
        # Time-based urgency
        time_score = self._calculate_time_urgency(email.timestamp)
        score += time_score["score"]
        reasons.extend(time_score["reasons"])
        
        # Cap the score at 100
        score = min(score, 100)
        
        # Determine priority level
        if score >= 80:
            priority_level = "urgent"
        elif score >= 60:
            priority_level = "high"
        elif score >= 40:
            priority_level = "medium"
        else:
            priority_level = "low"
        
        result = {
            "priority_score": score,
            "priority_level": priority_level,
            "reasons": reasons,
            "keyword_analysis": keyword_score,
            "time_analysis": time_score,
            "customer_tier": customer_tier
        }
        
        logger.info(f"Calculated priority for email {email.id}: {priority_level} (score: {score})")
        return result
    
    def _analyze_keywords(self, text: str) -> Dict[str, Any]:
        """Analyze text for urgent keywords."""
        text_lower = text.lower()
        score = 0
        found_keywords = []
        reasons = []
        
        for keyword, weight in self.urgent_keywords.items():
            if keyword in text_lower:
                score += weight
                found_keywords.append(keyword)
                reasons.append(f"Keyword '{keyword}' (+{weight})")
        
        return {
            "score": score,
            "found_keywords": found_keywords,
            "reasons": reasons
        }
    
    def _determine_customer_tier(self, email: str) -> str:
        """Determine customer tier based on email domain or other factors."""
        # This is a simplified implementation
        # In production, you'd query a customer database
        
        enterprise_domains = ["@company.com", "@enterprise.com", "@corp.com"]
        premium_domains = ["@premium.com", "@business.com"]
        
        if any(domain in email.lower() for domain in enterprise_domains):
            return "enterprise"
        elif any(domain in email.lower() for domain in premium_domains):
            return "premium"
        else:
            return "basic"
    
    def _calculate_time_urgency(self, timestamp: datetime) -> Dict[str, Any]:
        """Calculate time-based urgency."""
        now = datetime.utcnow()
        time_diff = now - timestamp
        
        score = 0
        reasons = []
        
        # Recent emails get higher priority
        if time_diff.total_seconds() < 3600:  # Less than 1 hour
            score += 10
            reasons.append("Recent email (+10)")
        elif time_diff.total_seconds() < 14400:  # Less than 4 hours
            score += 5
            reasons.append("Recent email (+5)")
        
        # Business hours urgency
        if timestamp.hour >= 9 and timestamp.hour <= 17:  # Business hours
            score += 5
            reasons.append("Business hours (+5)")
        
        return {
            "score": score,
            "reasons": reasons,
            "age_hours": time_diff.total_seconds() / 3600
        }
    
    def add_to_queue(self, email: EmailResponse, priority_data: Dict[str, Any]) -> bool:
        """Add email to priority queue."""
        return self.priority_queue.add_email(email, priority_data["priority_score"])
    
    def get_next_email(self) -> Optional[EmailResponse]:
        """Get next email from priority queue."""
        return self.priority_queue.get_next_urgent()
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get priority queue status."""
        return self.priority_queue.get_queue_status()
    
    def reorder_queue(self) -> int:
        """Reorder priority queue."""
        return self.priority_queue.reorder_by_priority()
    
    def remove_from_queue(self, email_id: int) -> bool:
        """Remove email from priority queue."""
        return self.priority_queue.remove_email(email_id)
    
    def clear_queue(self):
        """Clear priority queue."""
        self.priority_queue.clear()
    
    def get_priority_distribution(self, db: Session) -> Dict[str, int]:
        """Get priority distribution from database."""
        try:
            # Query database for priority distribution
            high_count = db.query(Email).filter(Email.priority >= 60).count()
            medium_count = db.query(Email).filter(Email.priority >= 40, Email.priority < 60).count()
            low_count = db.query(Email).filter(Email.priority < 40).count()
            
            return {
                "high": high_count,
                "medium": medium_count,
                "low": low_count
            }
        except Exception as e:
            logger.error(f"Failed to get priority distribution: {e}")
            return {"high": 0, "medium": 0, "low": 0}
