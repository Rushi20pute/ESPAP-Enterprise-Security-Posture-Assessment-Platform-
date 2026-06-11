import pytest


class TestAuth:
    def test_register_success(self, client):
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "new@test.com",
                "username": "newuser",
                "password": "StrongP@ss1",
                "full_name": "New User",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "new@test.com"
        assert "id" in data

    def test_register_duplicate_email(self, client):
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "dup@test.com",
                "username": "user1",
                "password": "StrongP@ss1",
                "full_name": "User 1",
            },
        )
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "dup@test.com",
                "username": "user2",
                "password": "StrongP@ss1",
                "full_name": "User 2",
            },
        )
        assert response.status_code == 409

    def test_login_success(self, client):
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "login@test.com",
                "username": "loginuser",
                "password": "StrongP@ss1",
                "full_name": "Login User",
            },
        )
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "login@test.com", "password": "StrongP@ss1"},
        )
        assert response.status_code == 200
        assert "access_token" in response.json()
        assert "refresh_token" in response.json()

    def test_login_wrong_password(self, client):
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "wrong@test.com",
                "username": "wronguser",
                "password": "StrongP@ss1",
                "full_name": "Wrong User",
            },
        )
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "wrong@test.com", "password": "WrongPass123!"},
        )
        assert response.status_code == 401

    def test_me_authenticated(self, client, auth_headers):
        response = client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["email"] == "test@sentinelx.io"

    def test_me_unauthenticated(self, client):
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 401

    def test_refresh_token(self, client):
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "refresh@test.com",
                "username": "refreshuser",
                "password": "StrongP@ss1",
                "full_name": "Refresh User",
            },
        )
        login = client.post(
            "/api/v1/auth/login",
            json={"email": "refresh@test.com", "password": "StrongP@ss1"},
        )
        refresh_token = login.json()["refresh_token"]

        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert response.status_code == 200
        assert "access_token" in response.json()
