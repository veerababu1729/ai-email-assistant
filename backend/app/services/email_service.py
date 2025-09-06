"""
Email service for Gmail API integration and email processing.
"""
import json
import re
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import base64

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.core.config import settings
from app.schemas.email import EmailCreate, EmailResponse
import logging

logger = logging.getLogger(__name__)


class EmailService:
    """Service for Gmail API operations and email processing."""
    
    def __init__(self, credentials_json: Optional[str] = None):
        """Initialize email service with Gmail credentials."""
        self.credentials_json = credentials_json
        self.service = None
        self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Gmail API service."""
        if not self.credentials_json:
            logger.warning("No Gmail credentials provided")
            return
        
        try:
            credentials_data = json.loads(self.credentials_json)
            credentials = Credentials.from_authorized_user_info(credentials_data)
            
            # Refresh credentials if needed
            if credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
            
            self.service = build('gmail', 'v1', credentials=credentials)
            logger.info("Gmail service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gmail service: {e}")
            self.service = None
    
    async def fetch_emails(self, query: str = None, max_results: int = None) -> List[Dict[str, Any]]:
        """
        Fetch emails from Gmail using the specified query.
        
        Args:
            query: Gmail search query (defaults to support email filters)
            max_results: Maximum number of emails to fetch
            
        Returns:
            List of email data dictionaries
        """
        if not self.service:
            raise Exception("Gmail service not initialized")
        
        if query is None:
            query = settings.support_email_filters
        
        if max_results is None:
            max_results = settings.max_emails_per_fetch
        
        try:
            # Search for messages
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            emails = []
            
            for message in messages:
                try:
                    email_data = await self._get_message_details(message['id'])
                    if email_data:
                        emails.append(email_data)
                except Exception as e:
                    logger.error(f"Error processing message {message['id']}: {e}")
                    continue
            
            logger.info(f"Fetched {len(emails)} emails")
            return emails
            
        except HttpError as e:
            logger.error(f"Gmail API error: {e}")
            raise Exception(f"Failed to fetch emails: {e}")
    
    async def _get_message_details(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific message."""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()
            
            headers = message['payload'].get('headers', [])
            header_dict = {header['name']: header['value'] for header in headers}
            
            # Extract basic information
            sender = header_dict.get('From', '')
            subject = header_dict.get('Subject', '')
            date_str = header_dict.get('Date', '')
            
            # Parse date
            try:
                from email.utils import parsedate_to_datetime
                timestamp = parsedate_to_datetime(date_str)
            except:
                timestamp = datetime.now(timezone.utc)
            
            # Extract email body
            body = self._extract_email_body(message['payload'])
            
            # Extract sender email
            sender_email = self._extract_email_address(sender)
            
            return {
                'gmail_id': message_id,
                'sender': sender,
                'sender_email': sender_email,
                'subject': subject,
                'body': body,
                'timestamp': timestamp,
                'thread_id': message.get('threadId'),
                'labels': message.get('labelIds', [])
            }
            
        except Exception as e:
            logger.error(f"Error getting message details for {message_id}: {e}")
            return None
    
    def _extract_email_body(self, payload: Dict[str, Any]) -> str:
        """Extract email body from Gmail message payload."""
        body = ""
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data', '')
                    if data:
                        body += base64.urlsafe_b64decode(data).decode('utf-8')
                elif part['mimeType'] == 'text/html' and not body:
                    data = part['body'].get('data', '')
                    if data:
                        # For HTML emails, we'll extract text content
                        html_content = base64.urlsafe_b64decode(data).decode('utf-8')
                        # Simple HTML tag removal (in production, use BeautifulSoup)
                        body = re.sub(r'<[^>]+>', '', html_content)
        else:
            # Single part message
            if payload['mimeType'] == 'text/plain':
                data = payload['body'].get('data', '')
                if data:
                    body = base64.urlsafe_b64decode(data).decode('utf-8')
        
        return body.strip()
    
    def _extract_email_address(self, sender: str) -> str:
        """Extract email address from sender string."""
        # Pattern to match email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        match = re.search(email_pattern, sender)
        return match.group(0) if match else sender
    
    async def send_email(self, to: str, subject: str, body: str, reply_to_message_id: str = None) -> bool:
        """
        Send an email through Gmail API.
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body
            reply_to_message_id: Gmail message ID to reply to (optional)
            
        Returns:
            True if email sent successfully, False otherwise
        """
        if not self.service:
            raise Exception("Gmail service not initialized")
        
        try:
            # Create message
            message = MIMEText(body)
            message['to'] = to
            message['subject'] = subject
            
            if reply_to_message_id:
                # Get the original message to set proper headers
                original_message = self.service.users().messages().get(
                    userId='me',
                    id=reply_to_message_id
                ).execute()
                
                headers = original_message['payload'].get('headers', [])
                header_dict = {header['name']: header['value'] for header in headers}
                
                # Set reply headers
                message['In-Reply-To'] = f"<{reply_to_message_id}>"
                message['References'] = header_dict.get('Message-ID', '')
                message['Subject'] = f"Re: {header_dict.get('Subject', subject)}"
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send message
            send_message = self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            logger.info(f"Email sent successfully: {send_message['id']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    async def mark_as_read(self, message_id: str) -> bool:
        """Mark an email as read."""
        if not self.service:
            raise Exception("Gmail service not initialized")
        
        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            
            logger.info(f"Marked message {message_id} as read")
            return True
            
        except Exception as e:
            logger.error(f"Failed to mark message as read: {e}")
            return False
    
    async def add_label(self, message_id: str, label_id: str) -> bool:
        """Add a label to an email."""
        if not self.service:
            raise Exception("Gmail service not initialized")
        
        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'addLabelIds': [label_id]}
            ).execute()
            
            logger.info(f"Added label {label_id} to message {message_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add label: {e}")
            return False
    
    def is_connected(self) -> bool:
        """Check if Gmail service is connected and authenticated."""
        return self.service is not None
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get detailed connection status."""
        if not self.is_connected():
            return {
                'connected': False,
                'error': 'Gmail service not initialized'
            }
        
        try:
            # Test the connection by getting user profile
            profile = self.service.users().getProfile(userId='me').execute()
            return {
                'connected': True,
                'email': profile.get('emailAddress'),
                'messages_total': profile.get('messagesTotal', 0),
                'threads_total': profile.get('threadsTotal', 0)
            }
        except Exception as e:
            return {
                'connected': False,
                'error': str(e)
            }
