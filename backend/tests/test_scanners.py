import pytest
from app.scanners.base import BaseScanner, ScanResult, ScanFinding
from app.engine.scoring_engine import ScoringEngine
from app.engine.compliance_engine import ComplianceEngine


class _TestScanner(BaseScanner):
    async def scan(self) -> ScanResult:
        return ScanResult(module="test", status="completed")
    def get_module_name(self) -> str:
        return "test"


class TestBaseScanner:
    def test_grade_calculation(self):
        scanner = _TestScanner("example.com")
        assert scanner.calculate_grade(96) == "A+"
        assert scanner.calculate_grade(92) == "A"
        assert scanner.calculate_grade(85) == "A-"
        assert scanner.calculate_grade(75) == "B"
        assert scanner.calculate_grade(65) == "C+"
        assert scanner.calculate_grade(50) == "D"
        assert scanner.calculate_grade(30) == "F"

    def test_risk_level(self):
        scanner = _TestScanner("example.com")
        assert scanner.calculate_risk_level(95) == "Informational"
        assert scanner.calculate_risk_level(75) == "Low Risk"
        assert scanner.calculate_risk_level(60) == "Medium Risk"
        assert scanner.calculate_risk_level(40) == "High Risk"
        assert scanner.calculate_risk_level(10) == "Critical Risk"


class TestScoringEngine:
    def test_perfect_score(self):
        engine = ScoringEngine()
        score = engine.calculate_module_score([])
        assert score == 100.0

    def test_all_passed(self):
        engine = ScoringEngine()
        findings = [
            ScanFinding(id="1", title="Test", description="", severity="HIGH", category="test", remediation="", is_passed=True),
        ]
        score = engine.calculate_module_score(findings)
        assert score == 100.0

    def test_critical_penalty(self):
        engine = ScoringEngine()
        findings = [
            ScanFinding(id="1", title="Test", description="", severity="CRITICAL", category="test", remediation="", is_passed=False),
        ]
        score = engine.calculate_module_score(findings)
        assert score < 100.0
        assert score >= 60.0

    def test_tls_not_connected_generates_capability_unknown(self):
        from app.scanners.ssl.ssl_scanner import SSLScanner
        scanner = SSLScanner("example.com")
        tls_info = {"TLS 1.0": False, "TLS 1.1": False, "TLS 1.2": False, "TLS 1.3": False}
        findings = scanner._create_tls_findings(tls_info, any_tls_connected=False)
        assert len(findings) == 1
        assert "TLS Capability Unknown" in findings[0].title
        assert findings[0].is_passed

    def test_tls_no_versions_no_tls_1_3_not_supported(self):
        from app.scanners.ssl.ssl_scanner import SSLScanner
        scanner = SSLScanner("example.com")
        tls_info = {"TLS 1.0": False, "TLS 1.1": False, "TLS 1.2": False, "TLS 1.3": False}
        findings = scanner._create_tls_findings(tls_info, any_tls_connected=False)
        titles = [f.title for f in findings]
        assert "TLS 1.3 Not Supported" not in titles
        assert "TLS 1.2 Supported" not in titles

    def test_tls_connected_generates_version_findings(self):
        from app.scanners.ssl.ssl_scanner import SSLScanner
        scanner = SSLScanner("example.com")
        tls_info = {"TLS 1.0": False, "TLS 1.1": False, "TLS 1.2": True, "TLS 1.3": True}
        findings = scanner._create_tls_findings(tls_info, any_tls_connected=True)
        titles = [f.title for f in findings]
        assert "TLS 1.2 Supported" in titles
        assert "TLS 1.3 Supported" in titles
        assert "TLS Capability Unknown" not in titles

    def test_tls_connected_no_tls_13_generates_not_supported(self):
        from app.scanners.ssl.ssl_scanner import SSLScanner
        scanner = SSLScanner("example.com")
        tls_info = {"TLS 1.0": False, "TLS 1.1": False, "TLS 1.2": True, "TLS 1.3": False}
        findings = scanner._create_tls_findings(tls_info, any_tls_connected=True)
        titles = [f.title for f in findings]
        assert "TLS 1.2 Supported" in titles
        assert "TLS 1.3 Not Supported" in titles

    def test_classify_error_connection_refused(self):
        from app.scanners.base import classify_error
        assert classify_error("Connection refused") == "Connection Refused"
        assert classify_error("ECONNREFUSED") == "Connection Refused"
        assert classify_error("ConnectionRefusedError") == "Connection Refused"

    def test_classify_error_timeout(self):
        from app.scanners.base import classify_error
        assert classify_error("timed out") == "Connection Timed Out"
        assert classify_error("TimeoutError") == "Connection Timed Out"
        assert classify_error("asyncio.TimeoutError") == "Connection Timed Out"

    def test_classify_error_tls_handshake(self):
        from app.scanners.base import classify_error
        assert classify_error("TLS handshake failed") == "TLS Handshake Failed"
        assert classify_error("SSL handshake error") == "TLS Handshake Failed"
        assert classify_error("SSLError") == "TLS Handshake Failed"

    def test_classify_error_dns(self):
        from app.scanners.base import classify_error
        assert classify_error("Name or service not known") == "DNS Resolution Failed"
        assert classify_error("DNS resolution failed") == "DNS Resolution Failed"
        assert classify_error("getaddrinfo") == "DNS Resolution Failed"

    def test_classify_error_port_closed(self):
        from app.scanners.base import classify_error
        assert classify_error("Connection closed") == "Port Closed"
        assert classify_error("ECONNRESET") == "Port Closed"

    def test_classify_error_host_unreachable(self):
        from app.scanners.base import classify_error
        assert classify_error("Host unreachable") == "Host Unreachable"
        assert classify_error("Network is unreachable") == "Host Unreachable"
        assert classify_error("No route to host") == "Connection Refused"

    def test_classify_error_all_connection_attempts(self):
        from app.scanners.base import classify_error
        assert classify_error("All connection attempts failed") == "Connection Refused"

    def test_classify_error_unknown(self):
        from app.scanners.base import classify_error
        result = classify_error("Some random error")
        assert "Assessment Error" in result
        assert classify_error("") == "No Diagnostic Information Available"
        assert classify_error(None) == "No Diagnostic Information Available"

    def test_ssl_score_capped_when_tls_not_connected(self):
        from app.scanners.ssl.ssl_scanner import SSLScanner
        scanner = SSLScanner("example.com")
        findings = [
            ScanFinding(id="1", title="TLS Capability Unknown", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
            ScanFinding(id="2", title="Certificate Information Unavailable", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
        ]
        score = scanner._calculate_score(findings, tls_connected=False, cert_retrieved=False)
        assert score == 40.0

    def test_ssl_score_capped_when_tls_connected_no_cert(self):
        from app.scanners.ssl.ssl_scanner import SSLScanner
        scanner = SSLScanner("example.com")
        findings = [
            ScanFinding(id="1", title="TLS 1.2 Supported", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
            ScanFinding(id="2", title="Certificate Information Unavailable", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
        ]
        score = scanner._calculate_score(findings, tls_connected=True, cert_retrieved=False)
        assert score == 65.0

    def test_ssl_score_full_when_fully_validated(self):
        from app.scanners.ssl.ssl_scanner import SSLScanner
        scanner = SSLScanner("example.com")
        findings = [
            ScanFinding(id="1", title="TLS 1.2 Supported", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
            ScanFinding(id="2", title="TLS 1.3 Supported", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
            ScanFinding(id="3", title="SSL Certificate Valid", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
        ]
        score = scanner._calculate_score(findings, tls_connected=True, cert_retrieved=True)
        assert score == 100.0

    def test_ssl_score_penalty_applied_within_cap(self):
        from app.scanners.ssl.ssl_scanner import SSLScanner
        scanner = SSLScanner("example.com")
        findings = [
            ScanFinding(id="1", title="TLS 1.0 Enabled", description="",
                        severity="HIGH", category="t", remediation="", is_passed=False),
            ScanFinding(id="2", title="TLS 1.2 Supported", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
            ScanFinding(id="3", title="SSL Certificate Valid", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
        ]
        score = scanner._calculate_score(findings, tls_connected=True, cert_retrieved=True)
        assert score == 75.0

    def test_ssl_grade_reflects_capped_score(self):
        from app.scanners.ssl.ssl_scanner import SSLScanner
        scanner = SSLScanner("example.com")
        findings = [
            ScanFinding(id="1", title="TLS Capability Unknown", description="",
                        severity="INFO", category="t", remediation="", is_passed=True),
        ]
        score = scanner._calculate_score(findings, tls_connected=False, cert_retrieved=False)
        grade = scanner._calculate_ssl_grade(score, findings)
        assert grade == "F"

    def test_make_failure_finding_classifies_error(self):
        from app.scanners.base import make_failure_finding
        finding = make_failure_finding("web", "Connection refused on port 80", "example.com")
        assert "Connection Refused" in finding.title
        assert finding.evidence["failure_reason"] == "Connection Refused"

    def test_make_failure_finding_classifies_timeout(self):
        from app.scanners.base import make_failure_finding
        finding = make_failure_finding("ssl", "timed out", "example.com")
        assert "Timed Out" in finding.title
        assert finding.evidence["failure_reason"] == "Connection Timed Out"

    def test_scoring_pipeline_includes_raw_and_confidence_scores(self):
        engine = ScoringEngine()
        result1 = ScanResult(module="web", status="completed", score=90.0, grade="A", risk_level="low")
        result2 = ScanResult(module="ssl", status="completed", score=80.0, grade="B", risk_level="low")
        overall = engine.calculate_overall({"web": result1, "ssl": result2}, confidence_pct=100.0)
        assert "raw_score" in overall
        assert "confidence_score" in overall
        assert overall["raw_score"] is not None
        assert overall["confidence_score"] is not None

    def test_overall_scoring(self):
        engine = ScoringEngine()
        result1 = ScanResult(module="web", status="completed", score=90.0, grade="A", risk_level="low")
        result2 = ScanResult(module="ssl", status="completed", score=80.0, grade="B", risk_level="low")

        overall = engine.calculate_overall({"web": result1, "ssl": result2})
        assert overall["score"] > 0
        assert "grade" in overall
        assert "risk_level" in overall


class TestComplianceEngine:
    def test_compliance_mapping(self):
        engine = ComplianceEngine()
        findings = [
            ScanFinding(
                id="1",
                title="Missing Content-Security-Policy",
                description="CSP is missing",
                severity="HIGH",
                category="HTTP Headers",
                remediation="Add CSP",
                is_passed=False,
            ),
        ]
        result = ScanResult(module="web", status="completed", findings=findings)
        mapping = engine.map_findings({"web": result})

        assert "frameworks" in mapping
        assert "coverage" in mapping
        assert len(mapping["findings_mapped"]) > 0
