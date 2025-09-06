"""
Tests for authentication endpoints.
"""
import pytest
from fastapi import status


class TestAuth:
    """Test authentication functionality."""
    
    def test_register_user(self, client, test_user_data):
        """Test user registration."""
        response = client.post("/api/auth/register", json=test_user_data)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert data["email"] == test_user_data["email"]
        assert data["is_active"] is True
        assert data["is_admin"] is False
        assert "created_at" in data
    
    def test_register_duplicate_user(self, client, test_user_data):
        """Test registering duplicate user."""
        # Register first user
        client.post("/api/auth/register", json=test_user_data)
        
        # Try to register same user again
        response = client.post("/api/auth/register", json=test_user_data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "already registered" in response.json()["detail"]
    
    def test_login_valid_credentials(self, client, test_user_data):
        """Test login with valid credentials."""
        # Register user first
        client.post("/api/auth/register", json=test_user_data)
        
        # Login
        response = client.post("/api/auth/login", json=test_user_data)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == test_user_data["email"]
        assert "access_token" in data["token"]
        assert data["token"]["token_type"] == "bearer"
    
    def test_login_invalid_credentials(self, client, test_user_data):
        """Test login with invalid credentials."""
        # Register user first
        client.post("/api/auth/register", json=test_user_data)
        
        # Try to login with wrong password
        invalid_data = test_user_data.copy()
        invalid_data["password"] = "wrongpassword"
        
        response = client.post("/api/auth/login", json=invalid_data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "Incorrect email or password" in response.json()["detail"]
    
    def test_login_nonexistent_user(self, client, test_user_data):
        """Test login with nonexistent user."""
        response = client.post("/api/auth/login", json=test_user_data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "Incorrect email or password" in response.json()["detail"]
    
    def test_get_current_user(self, client, auth_headers):
        """Test getting current user information."""
        response = client.get("/api/auth/me", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert "email" in data
        assert "is_active" in data
        assert "is_admin" in data
        assert "created_at" in data
    
    def test_get_current_user_unauthorized(self, client):
        """Test getting current user without authentication."""
        response = client.get("/api/auth/me")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_logout(self, client, auth_headers):
        """Test user logout."""
        response = client.post("/api/auth/logout", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        assert "Successfully logged out" in response.json()["message"]
    
    def test_gmail_auth_url(self, client, auth_headers):
        """Test getting Gmail authentication URL."""
        response = client.get("/api/auth/gmail/auth", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert "auth_url" in data
        assert "state" in data
        assert data["auth_url"].startswith("https://accounts.google.com")
    
    def test_gmail_status_not_connected(self, client, auth_headers):
        """Test Gmail status when not connected."""
        response = client.get("/api/auth/gmail/status", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert data["connected"] is False
        assert "No Gmail credentials found" in data["error"]
