import pytest
from app.engine.scoring_engine import ScoringEngine, NA_SCORE, NA_GRADE, NA_RISK
from app.scanners.base import (
    ScanFinding, ScanResult,
    MODULE_STATUS_COMPLETED, MODULE_STATUS_FAILED, MODULE_STATUS_NOT_APPLICABLE,
    ASSESSMENT_COMPLETED, ASSESSMENT_PARTIAL, ASSESSMENT_FAILED, ASSESSMENT_NOT_APPLICABLE,
    make_failure_finding, make_not_applicable_finding, classify_assessment_state,
)


class TestScoringEngine:
    def setup_method(self):
        self.engine = ScoringEngine()

    def test_perfect_score(self):
        score = self.engine.calculate_module_score([])
        assert score == 100.0

    def test_all_passed(self):
        findings = [
            ScanFinding(id="1", title="Test", description="", severity="HIGH",
                        category="test", remediation="", is_passed=True),
        ]
        score = self.engine.calculate_module_score(findings)
        assert score == 100.0

    def test_critical_penalty(self):
        findings = [
            ScanFinding(id="1", title="Test", description="", severity="CRITICAL",
                        category="test", remediation="", is_passed=False),
        ]
        score = self.engine.calculate_module_score(findings)
        assert score == 60.0

    def test_multiple_findings(self):
        findings = [
            ScanFinding(id="1", title="Test1", description="", severity="CRITICAL",
                        category="test", remediation="", is_passed=False),
            ScanFinding(id="2", title="Test2", description="", severity="HIGH",
                        category="test", remediation="", is_passed=False),
            ScanFinding(id="3", title="Test3", description="", severity="MEDIUM",
                        category="test", remediation="", is_passed=False),
        ]
        score = self.engine.calculate_module_score(findings)
        assert score == 20.0

    def test_cvss_multiplier(self):
        findings = [
            ScanFinding(id="1", title="Test", description="", severity="CRITICAL",
                        category="test", remediation="", is_passed=False, cvss_score=5.0),
        ]
        score = self.engine.calculate_module_score(findings)
        assert score == 80.0

    def test_grade_system(self):
        assert self.engine.calculate_grade(95) == "A+"
        assert self.engine.calculate_grade(90) == "A"
        assert self.engine.calculate_grade(85) == "A-"
        assert self.engine.calculate_grade(80) == "B+"
        assert self.engine.calculate_grade(75) == "B"
        assert self.engine.calculate_grade(70) == "B-"
        assert self.engine.calculate_grade(65) == "C+"
        assert self.engine.calculate_grade(60) == "C"
        assert self.engine.calculate_grade(55) == "C-"
        assert self.engine.calculate_grade(50) == "D"
        assert self.engine.calculate_grade(49) == "F"

    def test_weighted_scoring_zero_layers(self):
        """Web=0, SSL=0, Email=90, DNS=100, Cloud=100 should NOT produce A+"""
        web = ScanResult(module="web", status="completed", score=0.0, grade="F",
                         risk_level="critical",
                         findings=[ScanFinding(id="w1", title="F1", description="",
                                               severity="CRITICAL", category="t", remediation="",
                                               is_passed=False)])
        ssl = ScanResult(module="ssl", status="completed", score=0.0, grade="F",
                         risk_level="critical",
                         findings=[ScanFinding(id="s1", title="F2", description="",
                                               severity="CRITICAL", category="t", remediation="",
                                               is_passed=False)])
        email = ScanResult(module="email", status="completed", score=90.0, grade="A",
                           risk_level="low", findings=[])
        dns = ScanResult(module="dns", status="completed", score=100.0, grade="A+",
                         risk_level="informational", findings=[])
        cloud = ScanResult(module="cloud", status="completed", score=100.0, grade="A+",
                           risk_level="informational", findings=[])

        result = self.engine.calculate_overall({
            "web": web, "ssl": ssl, "email": email, "dns": dns, "cloud": cloud,
        })

        assert result["score"] < 70
        assert result["grade"][0] in "BCDF"
        assert "Critical" in result["risk_level"] or "High" in result["risk_level"]

    def test_risk_level_derived_from_severity(self):
        # 3 criticals = Critical Risk
        result = self.engine.calculate_risk_level(50, {"CRITICAL": 3, "HIGH": 0, "MEDIUM": 0, "LOW": 0}, 2)
        assert result == "Critical Risk"

        # 1 critical = High Risk
        result = self.engine.calculate_risk_level(60, {"CRITICAL": 1, "HIGH": 0, "MEDIUM": 0, "LOW": 0}, 1)
        assert result == "High Risk"

        # 3 highs = High Risk
        result = self.engine.calculate_risk_level(60, {"CRITICAL": 0, "HIGH": 3, "MEDIUM": 0, "LOW": 0}, 2)
        assert result == "High Risk"

        # score-based
        result = self.engine.calculate_risk_level(40, {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 1}, 1)
        assert result == "High Risk"

        result = self.engine.calculate_risk_level(90, {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}, 0)
        assert result == "Informational"

    def test_overall_with_missing_modules(self):
        web = ScanResult(module="web", status="completed", score=100.0, grade="A+",
                         risk_level="informational", findings=[])
        result = self.engine.calculate_overall({"web": web})
        assert result["score"] == 100.0
        assert result["grade"] == "A+"
        assert result["assessment_state"] == ASSESSMENT_COMPLETED

    def test_overall_no_completed_modules_empty_dict(self):
        result = self.engine.calculate_overall({})
        assert result["score"] is NA_SCORE
        assert result["grade"] == NA_GRADE
        assert result["risk_level"] == NA_RISK
        assert result["assessment_state"] == ASSESSMENT_NOT_APPLICABLE

    def test_overall_all_failed_modules(self):
        web = ScanResult(module="web", status="failed", score=0.0, grade="N/A",
                         risk_level="unknown",
                         findings=[ScanFinding(id="f1", title="Failed", description="",
                                               severity="INFO", category="t", remediation="",
                                               is_passed=True)])
        ssl = ScanResult(module="ssl", status="failed", score=0.0, grade="N/A",
                         risk_level="unknown",
                         findings=[ScanFinding(id="f2", title="Failed", description="",
                                               severity="INFO", category="t", remediation="",
                                               is_passed=True)])
        result = self.engine.calculate_overall({"web": web, "ssl": ssl})
        assert result["score"] is NA_SCORE
        assert result["grade"] == NA_GRADE
        assert result["assessment_state"] == ASSESSMENT_FAILED

    def test_overall_partial_completion(self):
        web = ScanResult(module="web", status="completed", score=100.0, grade="A+",
                         risk_level="informational", findings=[])
        ssl = ScanResult(module="ssl", status="failed", score=0.0, grade="N/A",
                         risk_level="unknown",
                         findings=[ScanFinding(id="f1", title="Failed", description="",
                                               severity="INFO", category="t", remediation="",
                                               is_passed=True)])
        result = self.engine.calculate_overall({"web": web, "ssl": ssl})
        assert result["score"] == 65.0
        assert result["grade"] == "C+"
        assert result["assessment_state"] == ASSESSMENT_PARTIAL
        assert result["completed_modules"] == 1

    def test_overall_with_not_applicable_modules(self):
        web = ScanResult(module="web", status="completed", score=100.0, grade="A+",
                         risk_level="informational", findings=[])
        ssl = ScanResult(module="ssl", status="completed", score=90.0, grade="A",
                         risk_level="low", findings=[])
        email = ScanResult(module="email", status="not_applicable",
                           findings=[ScanFinding(id="na1", title="N/A", description="",
                                                  severity="INFO", category="t", remediation="",
                                                  is_passed=True)])
        result = self.engine.calculate_overall({"web": web, "ssl": ssl, "email": email})
        assert result["score"] is not None
        assert result["grade"] != "N/A"
        assert result["assessment_state"] == ASSESSMENT_COMPLETED
        assert result["completed_modules"] == 2

    def test_overall_only_not_applicable(self):
        email = ScanResult(module="email", status="not_applicable",
                           findings=[])
        result = self.engine.calculate_overall({"email": email})
        assert result["score"] is NA_SCORE
        assert result["grade"] == NA_GRADE
        assert result["assessment_state"] == ASSESSMENT_NOT_APPLICABLE


class TestAssessmentStateHelpers:
    def test_assessment_completed(self):
        results = {
            "web": ScanResult(module="web", status="completed"),
            "ssl": ScanResult(module="ssl", status="completed"),
        }
        assert classify_assessment_state(results) == ASSESSMENT_COMPLETED

    def test_assessment_partial(self):
        results = {
            "web": ScanResult(module="web", status="completed"),
            "ssl": ScanResult(module="ssl", status="failed"),
        }
        assert classify_assessment_state(results) == ASSESSMENT_PARTIAL

    def test_assessment_failed(self):
        results = {
            "web": ScanResult(module="web", status="failed"),
            "ssl": ScanResult(module="ssl", status="failed"),
        }
        assert classify_assessment_state(results) == ASSESSMENT_FAILED

    def test_assessment_not_applicable(self):
        results = {
            "email": ScanResult(module="email", status="not_applicable"),
        }
        assert classify_assessment_state(results) == ASSESSMENT_NOT_APPLICABLE

    def test_assessment_empty(self):
        assert classify_assessment_state({}) == ASSESSMENT_NOT_APPLICABLE

    def test_make_failure_finding_known_error(self):
        finding = make_failure_finding("web", "Connection Refused", "example.com")
        assert "Connection Refused" in finding.title
        assert finding.severity == "INFO"
        assert finding.is_passed

    def test_make_failure_finding_unknown_error(self):
        finding = make_failure_finding("web", "Some random error", "example.com")
        assert "Assessment Error" in finding.title
        assert finding.severity == "INFO"

    def test_make_not_applicable_finding(self):
        finding = make_not_applicable_finding("email", "example.com")
        assert "Not Applicable" in finding.title
        assert finding.severity == "INFO"
        assert finding.is_passed
        assert finding.evidence.get("reason") == "not_applicable"


class TestNoneSafety:
    def test_mixed_none_and_valid_scores(self):
        engine = ScoringEngine()
        web = ScanResult(module="web", status=MODULE_STATUS_FAILED, score=None, grade="N/A", findings=[])
        ssl = ScanResult(module="ssl", status=MODULE_STATUS_COMPLETED, score=70.0, grade="B-", findings=[])
        dns = ScanResult(module="dns", status=MODULE_STATUS_FAILED, score=None, grade="N/A", findings=[])
        overall = engine.calculate_overall({"web": web, "ssl": ssl, "dns": dns})
        assert overall["score"] == 30.0
        assert overall["grade"] == "F"
        assert overall["assessment_state"] == ASSESSMENT_PARTIAL

    def test_all_none_scores_na(self):
        engine = ScoringEngine()
        web = ScanResult(module="web", status=MODULE_STATUS_FAILED, score=None, grade="N/A", findings=[])
        ssl = ScanResult(module="ssl", status=MODULE_STATUS_FAILED, score=None, grade="N/A", findings=[])
        overall = engine.calculate_overall({"web": web, "ssl": ssl})
        assert overall["score"] is NA_SCORE
        assert overall["grade"] == NA_GRADE

    def test_maturity_with_none_coverage(self):
        from app.engine.maturity_engine import MaturityEngine
        m = MaturityEngine()
        coverage = {
            "nist_csf": {"coverage_percentage": None, "status": "not_assessed"},
            "cis": {"coverage_percentage": None, "status": "not_assessed"},
        }
        result = m.calculate_maturity(70.0, 5, 2, coverage, 1)
        assert result["level"] > 0

    def test_scoring_with_none_module_scores_skipped(self):
        engine = ScoringEngine()
        web = ScanResult(module="web", status=MODULE_STATUS_COMPLETED, score=None, grade="N/A", findings=[])
        ssl = ScanResult(module="ssl", status=MODULE_STATUS_COMPLETED, score=80.0, grade="B+", findings=[])
        overall = engine.calculate_overall({"web": web, "ssl": ssl})
        assert overall["score"] == 80.0
        assert overall["completed_modules"] == 2

    def test_grade_adjust_confidence_high_no_cap(self):
        engine = ScoringEngine()
        web = ScanResult(module="web", status=MODULE_STATUS_COMPLETED, score=100.0, grade="A+", findings=[])
        overall = engine.calculate_overall({"web": web}, confidence_pct=95.0)
        assert overall["grade"] == "A+"

    def test_grade_adjust_confidence_low_caps_to_bplus(self):
        engine = ScoringEngine()
        web = ScanResult(module="web", status=MODULE_STATUS_COMPLETED, score=100.0, grade="A+", findings=[])
        overall = engine.calculate_overall({"web": web}, confidence_pct=50.0)
        assert overall["grade"] == "B+"

    def test_grade_adjust_confidence_very_low_caps_to_c(self):
        engine = ScoringEngine()
        web = ScanResult(module="web", status=MODULE_STATUS_COMPLETED, score=100.0, grade="A+", findings=[])
        overall = engine.calculate_overall({"web": web}, confidence_pct=20.0)
        assert overall["grade"] == "C"

    def test_grade_adjust_failed_module_penalty(self):
        engine = ScoringEngine()
        web = ScanResult(module="web", status=MODULE_STATUS_COMPLETED, score=100.0, grade="A+", findings=[])
        ssl = ScanResult(module="ssl", status=MODULE_STATUS_FAILED, score=None, grade="N/A", findings=[])
        overall = engine.calculate_overall({"web": web, "ssl": ssl}, confidence_pct=100.0)
        assert overall["grade"] != "A+"

    def test_grade_no_cap_when_confidence_high_and_all_complete(self):
        engine = ScoringEngine()
        web = ScanResult(module="web", status=MODULE_STATUS_COMPLETED, score=100.0, grade="A+", findings=[])
        ssl = ScanResult(module="ssl", status=MODULE_STATUS_COMPLETED, score=100.0, grade="A+", findings=[])
        overall = engine.calculate_overall({"web": web, "ssl": ssl}, confidence_pct=100.0)
        assert overall["grade"] == "A+"


class TestConfidenceEngine:
    def setup_method(self):
        from app.engine.scoring_engine import ConfidenceEngine
        self.engine = ConfidenceEngine()

    def test_empty_results(self):
        conf = self.engine.calculate({})
        assert conf["confidence_percentage"] == 0.0
        assert conf["confidence_level"] == "None"

    def test_all_completed(self):
        results = {
            "web": ScanResult(module="web", status="completed", score=100.0,
                              findings=[ScanFinding(id="1", title="OK", description="",
                                                     severity="INFO", category="t", remediation="",
                                                     is_passed=True)]),
            "ssl": ScanResult(module="ssl", status="completed", score=100.0,
                              findings=[ScanFinding(id="2", title="OK", description="",
                                                     severity="INFO", category="t", remediation="",
                                                     is_passed=True)]),
        }
        conf = self.engine.calculate(results)
        assert conf["confidence_percentage"] == 100.0
        assert conf["confidence_level"] == "High Confidence"
        assert conf["completed_modules"] == 2
        assert conf["applicable_modules"] == 2

    def test_partial_completion(self):
        results = {
            "web": ScanResult(module="web", status="completed", score=100.0,
                              findings=[ScanFinding(id="1", title="OK", description="",
                                                     severity="INFO", category="t", remediation="",
                                                     is_passed=True)]),
            "ssl": ScanResult(module="ssl", status="failed"),
        }
        conf = self.engine.calculate(results)
        assert conf["completed_modules"] == 1
        assert conf["applicable_modules"] == 2
        assert 0 < conf["confidence_percentage"] < 100
        assert conf["confidence_level"] in ("Medium Confidence", "Low Confidence")

    def test_all_failed(self):
        results = {
            "web": ScanResult(module="web", status="failed"),
            "ssl": ScanResult(module="ssl", status="failed"),
        }
        conf = self.engine.calculate(results)
        assert conf["completed_modules"] == 0
        assert conf["explanation"] is not None

    def test_with_not_applicable(self):
        results = {
            "web": ScanResult(module="web", status="completed", score=100.0,
                              findings=[ScanFinding(id="1", title="OK", description="",
                                                     severity="INFO", category="t", remediation="",
                                                     is_passed=True)]),
            "email": ScanResult(module="email", status="not_applicable"),
        }
        conf = self.engine.calculate(results)
        assert conf["completed_modules"] == 1
        assert conf["applicable_modules"] == 1
        assert conf["not_applicable_modules"] == 1
        assert conf["confidence_percentage"] == 100.0

    def test_explanation_format(self):
        results = {
            "web": ScanResult(module="web", status="completed", score=100.0,
                              findings=[ScanFinding(id="1", title="OK", description="",
                                                     severity="INFO", category="t", remediation="",
                                                     is_passed=True)]),
            "ssl": ScanResult(module="ssl", status="failed"),
        }
        conf = self.engine.calculate(results)
        assert isinstance(conf["explanation"], str)
        assert len(conf["explanation"]) > 0
        assert conf["explanation"].endswith(".")
