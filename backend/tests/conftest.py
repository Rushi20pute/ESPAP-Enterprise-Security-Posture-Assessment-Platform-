import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app
import os

os.environ["SECRET_KEY"] = "test-secret-key-for-testing-123456"
os.environ["DATABASE_URL"] = "sqlite:///./test_sentinelx.db"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["CORS_ORIGINS"] = '["*"]'

TEST_DATABASE_URL = "sqlite:///./test_sentinelx.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    db_session = TestingSessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def auth_headers(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@sentinelx.io",
            "username": "testuser",
            "password": "TestPass123!",
            "full_name": "Test User",
        },
    )
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "test@sentinelx.io", "password": "TestPass123!"},
    )
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def admin_headers(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@sentinelx.io",
            "username": "admin",
            "password": "AdminPass123!",
            "full_name": "Admin User",
        },
    )
    # Update user to admin
    db_session = TestingSessionLocal()
    from app.models.user import User
    user = db_session.query(User).filter(User.email == "admin@sentinelx.io").first()
    if user:
        user.role = "admin"
        user.is_superuser = True
        db_session.commit()
    db_session.close()

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@sentinelx.io", "password": "AdminPass123!"},
    )
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_scan(client, auth_headers):
    response = client.post(
        "/api/v1/scans",
        json={
            "target_type": "domain",
            "target_value": "example.com",
            "scan_type": "quick",
        },
        headers=auth_headers,
    )
    return response.json()
