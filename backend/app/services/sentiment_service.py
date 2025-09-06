"""
Sentiment analysis service for email processing.
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import re

from app.schemas.email import EmailResponse

logger = logging.getLogger(__name__)


class SentimentService:
    """Service for sentiment analysis and emotion detection."""
    
    def __init__(self):
        """Initialize sentiment service."""
        # Positive sentiment indicators
        self.positive_indicators = {
            "words": [
                "thank", "thanks", "appreciate", "great", "excellent", "good", "wonderful",
                "amazing", "fantastic", "love", "perfect", "satisfied", "happy", "pleased",
                "impressed", "outstanding", "brilliant", "superb", "marvelous", "delighted"
            ],
            "phrases": [
                "thank you", "much appreciated", "very happy", "great job", "well done",
                "keep up the good work", "excellent service", "highly recommend"
            ]
        }
        
        # Negative sentiment indicators
        self.negative_indicators = {
            "words": [
                "angry", "frustrated", "disappointed", "terrible", "awful", "horrible",
                "hate", "disgusted", "annoyed", "irritated", "upset", "mad", "furious",
                "outraged", "displeased", "unsatisfied", "unhappy", "disgusting", "pathetic"
            ],
            "phrases": [
                "not happy", "very disappointed", "terrible service", "worst experience",
                "completely unacceptable", "waste of time", "never again", "so angry",
                "extremely frustrated", "totally disappointed"
            ]
        }
        
        # Urgency indicators
        self.urgency_indicators = [
            "urgent", "immediately", "asap", "critical", "emergency", "right now",
            "cannot wait", "time sensitive", "deadline", "expires", "urgent matter"
        ]
        
        # Emotion categories
        self.emotion_categories = {
            "anger": ["angry", "furious", "mad", "outraged", "irritated", "annoyed"],
            "frustration": ["frustrated", "annoyed", "irritated", "fed up", "exasperated"],
            "satisfaction": ["satisfied", "happy", "pleased", "content", "delighted"],
            "disappointment": ["disappointed", "let down", "displeased", "unsatisfied"],
            "gratitude": ["thankful", "grateful", "appreciative", "thank you"],
            "concern": ["concerned", "worried", "anxious", "nervous", "troubled"]
        }
        
        logger.info("Sentiment service initialized")
    
    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment of the given text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with sentiment analysis results
        """
        text_lower = text.lower()
        
        # Calculate positive and negative scores
        positive_score = self._calculate_sentiment_score(text_lower, self.positive_indicators)
        negative_score = self._calculate_sentiment_score(text_lower, self.negative_indicators)
        
        # Determine overall sentiment
        if positive_score > negative_score:
            sentiment = "positive"
            confidence = min(0.95, positive_score / (positive_score + negative_score + 1))
        elif negative_score > positive_score:
            sentiment = "negative"
            confidence = min(0.95, negative_score / (positive_score + negative_score + 1))
        else:
            sentiment = "neutral"
            confidence = 0.5
        
        # Detect emotions
        emotions = self._detect_emotions(text_lower)
        
        # Detect urgency indicators
        urgency_indicators = self._detect_urgency_indicators(text_lower)
        
        # Calculate emotional intensity
        intensity = self._calculate_emotional_intensity(text_lower)
        
        result = {
            "sentiment": sentiment,
            "confidence": round(confidence, 3),
            "positive_score": positive_score,
            "negative_score": negative_score,
            "emotions": emotions,
            "urgency_indicators": urgency_indicators,
            "intensity": intensity,
            "reasoning": self._generate_reasoning(sentiment, confidence, emotions, urgency_indicators)
        }
        
        logger.info(f"Sentiment analysis: {sentiment} (confidence: {confidence})")
        return result
    
    def _calculate_sentiment_score(self, text: str, indicators: Dict[str, List[str]]) -> float:
        """Calculate sentiment score based on indicators."""
        score = 0.0
        
        # Word-based scoring
        for word in indicators["words"]:
            count = text.count(word)
            if count > 0:
                # Weight by word length and frequency
                weight = len(word) * 0.1 + count * 0.5
                score += weight
        
        # Phrase-based scoring (higher weight)
        for phrase in indicators["phrases"]:
            count = text.count(phrase)
            if count > 0:
                score += count * 2.0  # Phrases are more significant
        
        return score
    
    def _detect_emotions(self, text: str) -> List[str]:
        """Detect emotions in the text."""
        detected_emotions = []
        
        for emotion, keywords in self.emotion_categories.items():
            for keyword in keywords:
                if keyword in text:
                    detected_emotions.append(emotion)
                    break  # Only add each emotion once
        
        return detected_emotions
    
    def _detect_urgency_indicators(self, text: str) -> List[str]:
        """Detect urgency indicators in the text."""
        found_indicators = []
        
        for indicator in self.urgency_indicators:
            if indicator in text:
                found_indicators.append(indicator)
        
        return found_indicators
    
    def _calculate_emotional_intensity(self, text: str) -> str:
        """Calculate emotional intensity level."""
        # Count exclamation marks and caps
        exclamation_count = text.count('!')
        caps_ratio = sum(1 for c in text if c.isupper()) / len(text) if text else 0
        
        # Count intensity words
        intensity_words = ["very", "extremely", "absolutely", "completely", "totally", "incredibly"]
        intensity_count = sum(text.count(word) for word in intensity_words)
        
        # Calculate intensity score
        intensity_score = exclamation_count * 0.5 + caps_ratio * 10 + intensity_count * 0.3
        
        if intensity_score >= 3:
            return "high"
        elif intensity_score >= 1:
            return "medium"
        else:
            return "low"
    
    def _generate_reasoning(self, sentiment: str, confidence: float, emotions: List[str], urgency_indicators: List[str]) -> str:
        """Generate human-readable reasoning for sentiment analysis."""
        reasoning_parts = []
        
        # Sentiment reasoning
        if confidence > 0.8:
            reasoning_parts.append(f"Strong {sentiment} sentiment detected")
        elif confidence > 0.6:
            reasoning_parts.append(f"Moderate {sentiment} sentiment detected")
        else:
            reasoning_parts.append(f"Weak {sentiment} sentiment detected")
        
        # Emotion reasoning
        if emotions:
            reasoning_parts.append(f"Emotions: {', '.join(emotions)}")
        
        # Urgency reasoning
        if urgency_indicators:
            reasoning_parts.append(f"Urgency indicators: {', '.join(urgency_indicators)}")
        
        return "; ".join(reasoning_parts)
    
    def get_sentiment_trends(self, emails: List[EmailResponse], days: int = 7) -> Dict[str, Any]:
        """
        Analyze sentiment trends over time.
        
        Args:
            emails: List of email objects
            days: Number of days to analyze
            
        Returns:
            Dictionary with sentiment trends
        """
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        recent_emails = [email for email in emails if email.timestamp >= cutoff_date]
        
        if not recent_emails:
            return {
                "total_emails": 0,
                "sentiment_distribution": {"positive": 0, "negative": 0, "neutral": 0},
                "trend": "stable",
                "average_confidence": 0.0
            }
        
        # Count sentiments
        sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0}
        total_confidence = 0.0
        
        for email in recent_emails:
            if email.sentiment:
                sentiment_counts[email.sentiment] += 1
            if email.sentiment_confidence:
                total_confidence += email.sentiment_confidence
        
        # Calculate trend
        positive_ratio = sentiment_counts["positive"] / len(recent_emails)
        negative_ratio = sentiment_counts["negative"] / len(recent_emails)
        
        if positive_ratio > 0.6:
            trend = "improving"
        elif negative_ratio > 0.6:
            trend = "declining"
        else:
            trend = "stable"
        
        return {
            "total_emails": len(recent_emails),
            "sentiment_distribution": sentiment_counts,
            "trend": trend,
            "average_confidence": round(total_confidence / len(recent_emails), 3),
            "positive_ratio": round(positive_ratio, 3),
            "negative_ratio": round(negative_ratio, 3)
        }
    
    def get_emotion_analysis(self, emails: List[EmailResponse]) -> Dict[str, Any]:
        """
        Analyze emotion patterns across emails.
        
        Args:
            emails: List of email objects
            
        Returns:
            Dictionary with emotion analysis
        """
        emotion_counts = {}
        total_emails = len(emails)
        
        for email in emails:
            if hasattr(email, 'urgency_indicators') and email.urgency_indicators:
                for emotion in email.urgency_indicators:
                    emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
        
        # Calculate percentages
        emotion_percentages = {
            emotion: round((count / total_emails) * 100, 2)
            for emotion, count in emotion_counts.items()
        }
        
        # Find most common emotions
        most_common = sorted(emotion_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            "total_emails": total_emails,
            "emotion_counts": emotion_counts,
            "emotion_percentages": emotion_percentages,
            "most_common_emotions": most_common,
            "emotion_diversity": len(emotion_counts)
        }
    
    def is_urgent_sentiment(self, sentiment_data: Dict[str, Any]) -> bool:
        """Check if sentiment indicates urgency."""
        return (
            sentiment_data.get("sentiment") == "negative" and
            sentiment_data.get("confidence", 0) > 0.7 and
            len(sentiment_data.get("urgency_indicators", [])) > 0
        )
    
    def get_sentiment_summary(self, emails: List[EmailResponse]) -> Dict[str, Any]:
        """Get overall sentiment summary for a collection of emails."""
        if not emails:
            return {
                "total_emails": 0,
                "overall_sentiment": "neutral",
                "confidence": 0.0,
                "summary": "No emails to analyze"
            }
        
        # Calculate weighted average sentiment
        sentiment_weights = {"positive": 1, "neutral": 0, "negative": -1}
        weighted_sum = 0.0
        total_weight = 0.0
        
        for email in emails:
            if email.sentiment and email.sentiment_confidence:
                weight = email.sentiment_confidence
                weighted_sum += sentiment_weights[email.sentiment] * weight
                total_weight += weight
        
        if total_weight == 0:
            overall_sentiment = "neutral"
            confidence = 0.0
        else:
            average_score = weighted_sum / total_weight
            if average_score > 0.2:
                overall_sentiment = "positive"
            elif average_score < -0.2:
                overall_sentiment = "negative"
            else:
                overall_sentiment = "neutral"
            confidence = min(0.95, abs(average_score))
        
        # Generate summary
        positive_count = sum(1 for email in emails if email.sentiment == "positive")
        negative_count = sum(1 for email in emails if email.sentiment == "negative")
        neutral_count = sum(1 for email in emails if email.sentiment == "neutral")
        
        summary = f"Analyzed {len(emails)} emails: {positive_count} positive, {negative_count} negative, {neutral_count} neutral"
        
        return {
            "total_emails": len(emails),
            "overall_sentiment": overall_sentiment,
            "confidence": round(confidence, 3),
            "summary": summary,
            "breakdown": {
                "positive": positive_count,
                "negative": negative_count,
                "neutral": neutral_count
            }
        }
