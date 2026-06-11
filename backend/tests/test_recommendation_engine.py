import pytest
from app.engine.recommendation_engine import RecommendationEngine
from app.scanners.base import ScanFinding, ScanResult


class TestRecommendationEngine:
    def setup_method(self):
        self.engine = RecommendationEngine()

    def test_generates_recommendations(self):
        findings = [
            ScanFinding(id="1", title="Missing Content-Security-Policy",
                        description="CSP missing", severity="HIGH",
                        category="HTTP Security Headers", remediation="Add CSP",
                        is_passed=False),
        ]
        result = ScanResult(module="web", status="completed", findings=findings)
        recs = self.engine.generate_recommendations({"web": result}, 50.0)

        assert len(recs) > 0
        assert recs[0]["title"] == "Missing Content-Security-Policy"

    def test_passed_findings_excluded(self):
        passed = ScanFinding(id="1", title="Missing CSP", description="",
                             severity="HIGH", category="Headers",
                             remediation="Add CSP", is_passed=True)
        failed = ScanFinding(id="2", title="Missing HSTS", description="",
                             severity="HIGH", category="Headers",
                             remediation="Add HSTS", is_passed=False)
        result = ScanResult(module="web", status="completed", findings=[passed, failed])
        recs = self.engine.generate_recommendations({"web": result}, 80.0)

        titles = [r["title"] for r in recs]
        assert "Missing CSP" not in titles
        assert "Missing HSTS" in titles

    def test_priority_ordering(self):
        findings = [
            ScanFinding(id="1", title="Missing Content-Security-Policy",
                        description="", severity="CRITICAL",
                        category="Headers", remediation="Add CSP", is_passed=False),
            ScanFinding(id="2", title="Missing Referrer-Policy",
                        description="", severity="LOW",
                        category="Headers", remediation="Add RP", is_passed=False),
        ]
        result = ScanResult(module="web", status="completed", findings=findings)
        recs = self.engine.generate_recommendations({"web": result}, 50.0)

        assert recs[0]["priority_rank"] < recs[1]["priority_rank"]

    def test_top_risks(self):
        findings = [
            ScanFinding(id="1", title="Missing CSP", description="",
                        severity="CRITICAL", category="Headers",
                        remediation="Add CSP", is_passed=False),
            ScanFinding(id="2", title="Missing HSTS", description="",
                        severity="HIGH", category="Headers",
                        remediation="Add HSTS", is_passed=False),
            ScanFinding(id="3", title="Info Finding", description="",
                        severity="INFO", category="General",
                        remediation="None", is_passed=False),
        ]
        result = ScanResult(module="web", status="completed", findings=findings)
        risks = self.engine.generate_top_risks({"web": result})

        assert len(risks) == 2
        assert "Missing CSP" in risks
        assert "Missing HSTS" in risks

    def test_empty_results(self):
        recs = self.engine.generate_recommendations({}, 100.0)
        assert recs == []

        risks = self.engine.generate_top_risks({})
        assert risks == []
