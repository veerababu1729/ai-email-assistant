"""
LLM service for Gemini API integration and AI-powered email processing.
"""
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

from app.core.config import settings
from app.schemas.email import EmailResponse

logger = logging.getLogger(__name__)


class GeminiService:
    """Service for Google Gemini API operations."""
    
    def __init__(self):
        """Initialize Gemini service."""
        if not settings.gemini_api_key:
            logger.warning("Gemini API key not provided")
            return
        
        genai.configure(api_key=settings.gemini_api_key)
        self.model = genai.GenerativeModel('gemini-pro')
        
        # Configure safety settings
        self.safety_settings = {
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
        }
        
        logger.info("Gemini service initialized successfully")
    
    async def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment of the given text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with sentiment analysis results
        """
        if not self.model:
            raise Exception("Gemini service not initialized")
        
        prompt = f"""
        Analyze the sentiment of the following customer support email text.
        Return your analysis as a JSON object with the following structure:
        {{
            "sentiment": "positive", "negative", or "neutral",
            "confidence": 0.0 to 1.0,
            "emotions": ["emotion1", "emotion2"],
            "urgency_indicators": ["indicator1", "indicator2"],
            "reasoning": "Brief explanation of the analysis"
        }}
        
        Consider:
        - Overall tone and language used
        - Specific words that indicate emotion
        - Urgency indicators (immediate, critical, urgent, etc.)
        - Customer satisfaction level
        - Frustration or anger indicators
        
        Email text:
        {text}
        """
        
        try:
            response = await self._generate_content(prompt)
            result = json.loads(response)
            
            # Validate and clean the result
            result = self._validate_sentiment_result(result)
            
            logger.info(f"Sentiment analysis completed: {result['sentiment']} (confidence: {result['confidence']})")
            return result
            
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
            return {
                "sentiment": "neutral",
                "confidence": 0.0,
                "emotions": [],
                "urgency_indicators": [],
                "reasoning": f"Analysis failed: {str(e)}"
            }
    
    async def determine_priority(self, email_content: str, sentiment_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Determine priority level for an email.
        
        Args:
            email_content: Full email content
            sentiment_data: Previous sentiment analysis results
            
        Returns:
            Dictionary with priority analysis results
        """
        if not self.model:
            raise Exception("Gemini service not initialized")
        
        sentiment_info = ""
        if sentiment_data:
            sentiment_info = f"Sentiment: {sentiment_data.get('sentiment', 'unknown')} (confidence: {sentiment_data.get('confidence', 0)})"
        
        prompt = f"""
        Analyze the priority level of this customer support email.
        Return your analysis as a JSON object with the following structure:
        {{
            "priority_score": 0 to 100,
            "priority_level": "low", "medium", "high", or "urgent",
            "urgency_keywords": ["keyword1", "keyword2"],
            "business_impact": "low", "medium", or "high",
            "customer_tier": "basic", "premium", or "enterprise" (if determinable),
            "reasoning": "Detailed explanation of priority determination"
        }}
        
        Consider:
        - Urgency keywords: critical, urgent, immediately, down, cannot access, broken, emergency
        - Business impact: revenue loss, customer churn risk, service disruption
        - Customer tier: premium customers get higher priority
        - Sentiment: negative sentiment increases priority
        - Technical severity: system down, data loss, security issues
        - Time sensitivity: deadlines, SLA requirements
        
        {sentiment_info}
        
        Email content:
        {email_content}
        """
        
        try:
            response = await self._generate_content(prompt)
            result = json.loads(response)
            
            # Validate and clean the result
            result = self._validate_priority_result(result)
            
            logger.info(f"Priority analysis completed: {result['priority_level']} (score: {result['priority_score']})")
            return result
            
        except Exception as e:
            logger.error(f"Priority analysis failed: {e}")
            return {
                "priority_score": 50,
                "priority_level": "medium",
                "urgency_keywords": [],
                "business_impact": "medium",
                "customer_tier": "basic",
                "reasoning": f"Analysis failed: {str(e)}"
            }
    
    async def generate_response(self, email: EmailResponse, context: str = "") -> Dict[str, Any]:
        """
        Generate a context-aware response for an email.
        
        Args:
            email: Email object with all details
            context: Additional context or knowledge base information
            
        Returns:
            Dictionary with generated response and metadata
        """
        if not self.model:
            raise Exception("Gemini service not initialized")
        
        # Build context information
        context_info = f"""
        Customer Information:
        - Sender: {email.sender}
        - Email: {email.sender_email}
        - Sentiment: {email.sentiment} (confidence: {email.sentiment_confidence})
        - Priority: {email.priority} - {email.priority_reason}
        - Issue Type: {email.issue_type or 'Not specified'}
        - Received: {email.timestamp}
        
        Additional Context:
        {context}
        """
        
        prompt = f"""
        You are a professional customer support representative for an AI-powered email management system.
        Generate a helpful, empathetic, and professional response to this customer email.
        
        Guidelines:
        1. Acknowledge the customer's concern and show empathy
        2. Use a tone appropriate to their sentiment and urgency
        3. Provide specific, actionable help based on their query
        4. Include next steps or escalation if needed
        5. Be concise but comprehensive
        6. Maintain a professional yet friendly tone
        7. If you don't have enough information, ask clarifying questions
        
        {context_info}
        
        Customer Email:
        Subject: {email.subject}
        
        {email.body}
        
        Generate a response that addresses their needs professionally and helpfully.
        """
        
        try:
            response = await self._generate_content(prompt)
            
            # Generate response metadata
            metadata = await self._analyze_response_quality(response, email)
            
            result = {
                "response": response,
                "confidence": metadata.get("confidence", 0.8),
                "tone": metadata.get("tone", "professional"),
                "completeness": metadata.get("completeness", 0.8),
                "action_items": metadata.get("action_items", []),
                "requires_follow_up": metadata.get("requires_follow_up", False),
                "generated_at": datetime.utcnow().isoformat()
            }
            
            logger.info(f"Response generated successfully (confidence: {result['confidence']})")
            return result
            
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return {
                "response": "I apologize, but I'm experiencing technical difficulties. Please contact our support team directly for immediate assistance.",
                "confidence": 0.0,
                "tone": "apologetic",
                "completeness": 0.3,
                "action_items": ["Contact support team"],
                "requires_follow_up": True,
                "generated_at": datetime.utcnow().isoformat(),
                "error": str(e)
            }
    
    async def extract_information(self, email_content: str) -> Dict[str, Any]:
        """
        Extract structured information from email content.
        
        Args:
            email_content: Email content to analyze
            
        Returns:
            Dictionary with extracted information
        """
        if not self.model:
            raise Exception("Gemini service not initialized")
        
        prompt = f"""
        Extract structured information from this customer support email.
        Return your analysis as a JSON object with the following structure:
        {{
            "issue_type": "technical", "billing", "account", "feature_request", "complaint", or "other",
            "product_mentions": ["product1", "product2"],
            "contact_details": {{
                "phone": "phone_number_if_mentioned",
                "account_id": "account_id_if_mentioned",
                "order_id": "order_id_if_mentioned"
            }},
            "urgency_indicators": ["indicator1", "indicator2"],
            "technical_details": "Any technical information mentioned",
            "customer_requests": ["request1", "request2"],
            "keywords": ["keyword1", "keyword2"]
        }}
        
        Email content:
        {email_content}
        """
        
        try:
            response = await self._generate_content(prompt)
            result = json.loads(response)
            
            # Validate and clean the result
            result = self._validate_extraction_result(result)
            
            logger.info(f"Information extraction completed: {result['issue_type']}")
            return result
            
        except Exception as e:
            logger.error(f"Information extraction failed: {e}")
            return {
                "issue_type": "other",
                "product_mentions": [],
                "contact_details": {},
                "urgency_indicators": [],
                "technical_details": "",
                "customer_requests": [],
                "keywords": []
            }
    
    async def _generate_content(self, prompt: str) -> str:
        """Generate content using Gemini API."""
        try:
            response = self.model.generate_content(
                prompt,
                safety_settings=self.safety_settings
            )
            return response.text
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise
    
    async def _analyze_response_quality(self, response: str, email: EmailResponse) -> Dict[str, Any]:
        """Analyze the quality of a generated response."""
        prompt = f"""
        Analyze the quality of this customer support response.
        Return a JSON object with:
        {{
            "confidence": 0.0 to 1.0,
            "tone": "professional", "friendly", "empathetic", "urgent",
            "completeness": 0.0 to 1.0,
            "action_items": ["item1", "item2"],
            "requires_follow_up": true/false
        }}
        
        Original email sentiment: {email.sentiment}
        Original email priority: {email.priority}
        
        Response to analyze:
        {response}
        """
        
        try:
            analysis = await self._generate_content(prompt)
            return json.loads(analysis)
        except:
            return {
                "confidence": 0.8,
                "tone": "professional",
                "completeness": 0.8,
                "action_items": [],
                "requires_follow_up": False
            }
    
    def _validate_sentiment_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean sentiment analysis result."""
        valid_sentiments = ["positive", "negative", "neutral"]
        
        return {
            "sentiment": result.get("sentiment", "neutral") if result.get("sentiment") in valid_sentiments else "neutral",
            "confidence": max(0.0, min(1.0, float(result.get("confidence", 0.5)))),
            "emotions": result.get("emotions", []) if isinstance(result.get("emotions"), list) else [],
            "urgency_indicators": result.get("urgency_indicators", []) if isinstance(result.get("urgency_indicators"), list) else [],
            "reasoning": result.get("reasoning", "No reasoning provided")
        }
    
    def _validate_priority_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean priority analysis result."""
        valid_levels = ["low", "medium", "high", "urgent"]
        valid_impacts = ["low", "medium", "high"]
        valid_tiers = ["basic", "premium", "enterprise"]
        
        return {
            "priority_score": max(0, min(100, int(result.get("priority_score", 50)))),
            "priority_level": result.get("priority_level", "medium") if result.get("priority_level") in valid_levels else "medium",
            "urgency_keywords": result.get("urgency_keywords", []) if isinstance(result.get("urgency_keywords"), list) else [],
            "business_impact": result.get("business_impact", "medium") if result.get("business_impact") in valid_impacts else "medium",
            "customer_tier": result.get("customer_tier", "basic") if result.get("customer_tier") in valid_tiers else "basic",
            "reasoning": result.get("reasoning", "No reasoning provided")
        }
    
    def _validate_extraction_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean information extraction result."""
        valid_issue_types = ["technical", "billing", "account", "feature_request", "complaint", "other"]
        
        return {
            "issue_type": result.get("issue_type", "other") if result.get("issue_type") in valid_issue_types else "other",
            "product_mentions": result.get("product_mentions", []) if isinstance(result.get("product_mentions"), list) else [],
            "contact_details": result.get("contact_details", {}) if isinstance(result.get("contact_details"), dict) else {},
            "urgency_indicators": result.get("urgency_indicators", []) if isinstance(result.get("urgency_indicators"), list) else [],
            "technical_details": str(result.get("technical_details", "")),
            "customer_requests": result.get("customer_requests", []) if isinstance(result.get("customer_requests"), list) else [],
            "keywords": result.get("keywords", []) if isinstance(result.get("keywords"), list) else []
        }
    
    def is_available(self) -> bool:
        """Check if Gemini service is available."""
        return self.model is not None
