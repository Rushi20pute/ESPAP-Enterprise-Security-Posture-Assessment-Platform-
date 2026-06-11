import pytest
from unittest.mock import patch, AsyncMock
from app.scanners.web.web_scanner import WebSecurityScanner


class TestWebSecurityScanner:
    @pytest.mark.asyncio
    async def test_scan_connection_error(self):
        scanner = WebSecurityScanner("nonexistent.domain.test")
        result = await scanner.scan()
        assert result.status == "failed"
        assert result.error is not None

    def test_normalize_url(self):
        scanner = WebSecurityScanner.__new__(WebSecurityScanner)
        assert scanner._normalize_url("example.com") == "https://example.com"
        assert scanner._normalize_url("https://example.com") == "https://example.com"
        assert scanner._normalize_url("http://example.com") == "http://example.com"

    def test_calculate_score_no_findings(self):
        scanner = WebSecurityScanner.__new__(WebSecurityScanner)
        score = scanner._calculate_score([])
        assert score == 100.0

    def test_calculate_score_with_findings(self):
        scanner = WebSecurityScanner.__new__(WebSecurityScanner)
        findings = [
            type('Finding', (), {'is_passed': False, 'severity': 'HIGH'})(),
            type('Finding', (), {'is_passed': False, 'severity': 'LOW'})(),
        ]
        score = scanner._calculate_score(findings)
        assert score < 100.0
