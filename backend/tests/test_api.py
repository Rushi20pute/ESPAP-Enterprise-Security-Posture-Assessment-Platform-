import pytest


class TestAPI:
    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_root(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert "app" in response.json()

    def test_dashboard_requires_auth(self, client):
        response = client.get("/api/v1/dashboard/overview")
        assert response.status_code == 401

    def test_dashboard_authenticated(self, client, auth_headers):
        response = client.get("/api/v1/dashboard/overview", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "overall_score" in data

    def test_create_scan(self, client, auth_headers):
        response = client.post(
            "/api/v1/scans",
            json={
                "target_type": "domain",
                "target_value": "example.com",
                "scan_type": "quick",
            },
            headers=auth_headers,
        )
        assert response.status_code in (200, 201)
        data = response.json()
        assert data["target_value"] == "example.com"

    def test_list_scans(self, client, auth_headers):
        client.post(
            "/api/v1/scans",
            json={"target_type": "domain", "target_value": "test.com", "scan_type": "full"},
            headers=auth_headers,
        )
        response = client.get("/api/v1/scans", headers=auth_headers)
        assert response.status_code == 200

    def test_scan_summary(self, client, auth_headers):
        response = client.get("/api/v1/scans/summary", headers=auth_headers)
        assert response.status_code == 200

    def test_admin_users_requires_admin(self, client, auth_headers):
        response = client.get("/api/v1/admin/users", headers=auth_headers)
        assert response.status_code == 403

    def test_admin_users_as_admin(self, client, admin_headers):
        response = client.get("/api/v1/admin/users", headers=admin_headers)
        assert response.status_code == 200
