"""
Pytest configuration and fixtures for testing.
"""
import pytest
import asyncio
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import get_db, Base
from app.core.config import settings

# Test database URL
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

# Create test engine
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Create test session
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test."""
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        # Drop tables
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with database dependency override."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def test_user_data():
    """Sample user data for testing."""
    return {
        "email": "test@example.com",
        "password": "testpassword123"
    }


@pytest.fixture
def test_email_data():
    """Sample email data for testing."""
    return {
        "gmail_id": "test_gmail_id_123",
        "sender": "John Doe",
        "sender_email": "john@example.com",
        "subject": "Test Email Subject",
        "body": "This is a test email body content.",
        "timestamp": "2024-01-01T10:00:00Z"
    }


@pytest.fixture
def auth_headers(client, test_user_data):
    """Get authentication headers for testing."""
    # Register user
    response = client.post("/api/auth/register", json=test_user_data)
    assert response.status_code == 200
    
    # Login user
    response = client.post("/api/auth/login", json=test_user_data)
    assert response.status_code == 200
    
    token = response.json()["token"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_emails(db_session, test_email_data):
    """Create sample emails in the database."""
    from app.models.email import Email
    
    emails = []
    for i in range(5):
        email_data = test_email_data.copy()
        email_data["gmail_id"] = f"test_gmail_id_{i}"
        email_data["subject"] = f"Test Email {i}"
        email_data["sender_email"] = f"user{i}@example.com"
        
        email = Email(**email_data)
        db_session.add(email)
        emails.append(email)
    
    db_session.commit()
    return emails
