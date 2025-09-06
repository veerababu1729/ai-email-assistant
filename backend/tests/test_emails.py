"""
Tests for email management endpoints.
"""
import pytest
from fastapi import status


class TestEmails:
    """Test email management functionality."""
    
    def test_fetch_emails_unauthorized(self, client):
        """Test fetching emails without authentication."""
        response = client.post("/api/emails/fetch")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_fetch_emails_no_gmail_connection(self, client, auth_headers):
        """Test fetching emails without Gmail connection."""
        response = client.post("/api/emails/fetch", headers=auth_headers)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Gmail not connected" in response.json()["detail"]
    
    def test_list_emails_unauthorized(self, client):
        """Test listing emails without authentication."""
        response = client.get("/api/emails/list")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_list_emails_empty(self, client, auth_headers):
        """Test listing emails when none exist."""
        response = client.get("/api/emails/list", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert data["emails"] == []
        assert data["total"] == 0
        assert data["page"] == 1
        assert data["limit"] == 20
    
    def test_list_emails_with_data(self, client, auth_headers, sample_emails):
        """Test listing emails with existing data."""
        response = client.get("/api/emails/list", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert len(data["emails"]) == 5
        assert data["total"] == 5
        assert data["page"] == 1
        assert data["limit"] == 20
    
    def test_list_emails_pagination(self, client, auth_headers, sample_emails):
        """Test email list pagination."""
        response = client.get("/api/emails/list?page=1&limit=2", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert len(data["emails"]) == 2
        assert data["total"] == 5
        assert data["page"] == 1
        assert data["limit"] == 2
        assert data["total_pages"] == 3
    
    def test_list_emails_filter_by_status(self, client, auth_headers, sample_emails):
        """Test filtering emails by status."""
        response = client.get("/api/emails/list?status=new", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert len(data["emails"]) == 5  # All sample emails are new
        assert all(email["status"] == "new" for email in data["emails"])
    
    def test_list_emails_search(self, client, auth_headers, sample_emails):
        """Test searching emails."""
        response = client.get("/api/emails/list?search=Test Email 0", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert len(data["emails"]) == 1
        assert "Test Email 0" in data["emails"][0]["subject"]
    
    def test_get_email_unauthorized(self, client, sample_emails):
        """Test getting email without authentication."""
        email_id = sample_emails[0].id
        response = client.get(f"/api/emails/{email_id}")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_get_email_not_found(self, client, auth_headers):
        """Test getting non-existent email."""
        response = client.get("/api/emails/999", headers=auth_headers)
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Email not found" in response.json()["detail"]
    
    def test_get_email_success(self, client, auth_headers, sample_emails):
        """Test getting existing email."""
        email_id = sample_emails[0].id
        response = client.get(f"/api/emails/{email_id}", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert data["id"] == email_id
        assert data["subject"] == "Test Email 0"
        assert data["sender"] == "John Doe"
    
    def test_analyze_email_unauthorized(self, client, sample_emails):
        """Test analyzing email without authentication."""
        email_id = sample_emails[0].id
        response = client.post(f"/api/emails/{email_id}/analyze")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_analyze_email_not_found(self, client, auth_headers):
        """Test analyzing non-existent email."""
        response = client.post("/api/emails/999/analyze", headers=auth_headers)
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Email not found" in response.json()["detail"]
    
    def test_analyze_email_no_ai_service(self, client, auth_headers, sample_emails):
        """Test analyzing email when AI service is not available."""
        email_id = sample_emails[0].id
        response = client.post(f"/api/emails/{email_id}/analyze", headers=auth_headers)
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "AI services not available" in response.json()["detail"]
    
    def test_generate_response_unauthorized(self, client, sample_emails):
        """Test generating response without authentication."""
        email_id = sample_emails[0].id
        response = client.post(f"/api/emails/{email_id}/generate-response")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_generate_response_not_found(self, client, auth_headers):
        """Test generating response for non-existent email."""
        response = client.post("/api/emails/999/generate-response", headers=auth_headers)
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Email not found" in response.json()["detail"]
    
    def test_generate_response_no_ai_service(self, client, auth_headers, sample_emails):
        """Test generating response when AI service is not available."""
        email_id = sample_emails[0].id
        response = client.post(f"/api/emails/{email_id}/generate-response", headers=auth_headers)
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "AI service not available" in response.json()["detail"]
    
    def test_send_response_unauthorized(self, client, sample_emails):
        """Test sending response without authentication."""
        email_id = sample_emails[0].id
        response = client.post(f"/api/emails/{email_id}/send-response")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_send_response_not_found(self, client, auth_headers):
        """Test sending response for non-existent email."""
        response = client.post("/api/emails/999/send-response", headers=auth_headers)
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Email or response not found" in response.json()["detail"]
    
    def test_send_response_no_gmail_connection(self, client, auth_headers, sample_emails):
        """Test sending response without Gmail connection."""
        email_id = sample_emails[0].id
        response = client.post(f"/api/emails/{email_id}/send-response", headers=auth_headers)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Gmail not connected" in response.json()["detail"]
    
    def test_dashboard_stats_unauthorized(self, client):
        """Test getting dashboard stats without authentication."""
        response = client.get("/api/emails/dashboard/stats")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_dashboard_stats_success(self, client, auth_headers, sample_emails):
        """Test getting dashboard stats successfully."""
        response = client.get("/api/emails/dashboard/stats", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert "total_emails" in data
        assert "unread_emails" in data
        assert "urgent_emails" in data
        assert "pending_responses" in data
        assert "today_received" in data
        assert "today_resolved" in data
        assert "avg_response_time" in data
        assert "sentiment_distribution" in data
        assert "priority_distribution" in data
        assert "recent_emails" in data
        
        assert data["total_emails"] == 5
        assert data["unread_emails"] == 5  # All sample emails are unread
        assert data["urgent_emails"] == 0  # No urgent emails by default
        assert data["pending_responses"] == 5  # All emails need responses
