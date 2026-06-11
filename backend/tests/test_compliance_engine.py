import pytest
from app.engine.compliance_engine import ComplianceEngine
from app.scanners.base import ScanFinding, ScanResult


class TestComplianceEngine:
    def setup_method(self):
        self.engine = ComplianceEngine()

    def test_finding_mapping(self):
        findings = [
            ScanFinding(id="1", title="Missing Content-Security-Policy",
                        description="CSP is missing", severity="HIGH",
                        category="HTTP Headers", remediation="Add CSP", is_passed=False),
        ]
        result = ScanResult(module="web", status="completed", findings=findings)
        mapping = self.engine.map_findings({"web": result})

        assert "frameworks" in mapping
        assert "coverage" in mapping
        assert len(mapping["findings_mapped"]) > 0

        fm = mapping["findings_mapped"][0]
        assert fm["title"] == "Missing Content-Security-Policy"
        assert "nist_csf" in fm["mappings"]
        assert "cis" in fm["mappings"]

    def test_mapping_not_found(self):
        findings = [
            ScanFinding(id="1", title="Unknown Finding",
                        description="Something unusual", severity="HIGH",
                        category="General", remediation="Fix it", is_passed=False),
        ]
        result = ScanResult(module="web", status="completed", findings=findings)
        mapping = self.engine.map_findings({"web": result})

        assert len(mapping["findings_mapped"]) > 0
        assert mapping["findings_mapped"][0]["mappings"] == {}

    def test_coverage_calculation(self):
        findings = [
            ScanFinding(id="1", title="Missing Content-Security-Policy",
                        description="CSP missing", severity="HIGH",
                        category="Headers", remediation="Add CSP", is_passed=False),
            ScanFinding(id="2", title="Missing Strict-Transport-Security",
                        description="HSTS missing", severity="HIGH",
                        category="Headers", remediation="Add HSTS", is_passed=False),
        ]
        result = ScanResult(module="web", status="completed", findings=findings)
        mapping = self.engine.map_findings({"web": result})

        coverage = mapping["coverage"]
        for fw_key in ["nist_csf", "cis", "owasp", "iso27001"]:
            assert fw_key in coverage
            assert coverage[fw_key]["total_controls_mapped"] > 0
            assert coverage[fw_key]["controls_failed"] == coverage[fw_key]["total_controls_mapped"]

    def test_partial_coverage(self):
        passed = ScanFinding(id="1", title="Missing Content-Security-Policy",
                             description="CSP present", severity="INFO",
                             category="Headers", remediation="None", is_passed=True)
        failed = ScanFinding(id="2", title="Missing Strict-Transport-Security",
                             description="HSTS missing", severity="HIGH",
                             category="Headers", remediation="Add HSTS", is_passed=False)
        result = ScanResult(module="web", status="completed", findings=[passed, failed])
        mapping = self.engine.map_findings({"web": result})

        coverage = mapping["coverage"]
        any_partial = any(
            c["controls_passed"] > 0 and c["controls_failed"] > 0
            for c in coverage.values()
        )
        assert any_partial

    def test_four_frameworks_present(self):
        findings = [
            ScanFinding(id="1", title="Missing Content-Security-Policy",
                        description="CSP missing", severity="HIGH",
                        category="Headers", remediation="Add CSP", is_passed=False),
        ]
        result = ScanResult(module="web", status="completed", findings=findings)
        mapping = self.engine.map_findings({"web": result})

        assert set(mapping["coverage"].keys()) == {"nist_csf", "cis", "owasp", "iso27001"}

    def test_summary_generation(self):
        findings = [
            ScanFinding(id="1", title="Missing Content-Security-Policy",
                        description="CSP missing", severity="HIGH",
                        category="Headers", remediation="Add CSP", is_passed=True),
            ScanFinding(id="2", title="Missing Strict-Transport-Security",
                        description="HSTS missing", severity="HIGH",
                        category="Headers", remediation="Add HSTS", is_passed=True),
        ]
        result = ScanResult(module="web", status="completed", findings=findings)
        mapping = self.engine.map_findings({"web": result})

        assert "summary" in mapping
        assert len(mapping["summary"]) > 0

    def test_get_finding_mappings(self):
        finding = ScanFinding(id="1", title="Missing Content-Security-Policy",
                              description="CSP missing", severity="HIGH",
                              category="Headers", remediation="Add CSP", is_passed=False)
        mappings = self.engine.get_finding_mappings(finding, "web")
        assert "nist_csf" in mappings
        assert "cis" in mappings

    def test_not_assessed_when_no_findings_mapped(self):
        findings = [
            ScanFinding(id="1", title="Unknown Finding",
                        description="Something unusual", severity="HIGH",
                        category="General", remediation="Fix it", is_passed=False),
        ]
        result = ScanResult(module="email", status="completed", findings=findings)
        mapping = self.engine.map_findings({"email": result})

        for fw_key in ["nist_csf", "cis", "owasp", "iso27001"]:
            cov = mapping["coverage"][fw_key]
            assert cov["status"] == "not_assessed"
            assert cov["coverage_percentage"] is None
            assert cov["total_controls_mapped"] == 0

    def test_summary_empty_when_no_controls(self):
        result = ScanResult(module="email", status="completed", findings=[])
        mapping = self.engine.map_findings({"email": result})
        assert "not available" in mapping["summary"]

    def test_unique_control_counting(self):
        f1 = ScanFinding(id="1", title="Missing Content-Security-Policy",
                         description="CSP missing", severity="HIGH",
                         category="Headers", remediation="Add CSP", is_passed=False)
        f2 = ScanFinding(id="2", title="Missing Strict-Transport-Security",
                         description="HSTS missing", severity="HIGH",
                         category="Headers", remediation="Add HSTS", is_passed=False)
        result = ScanResult(module="web", status="completed", findings=[f1, f2])
        mapping = self.engine.map_findings({"web": result})

        # CSP maps to NIST: PR.PT-2, PR.AC-4
        # HSTS maps to NIST: PR.DS-2, PR.AC-3
        # Unique NIST controls should be 4 (PR.PT-2, PR.AC-4, PR.DS-2, PR.AC-3)
        nist = mapping["coverage"]["nist_csf"]
        assert nist["total_controls_mapped"] == 4, f"Expected 4 unique NIST controls, got {nist['total_controls_mapped']}"

        # Both findings fail, so all 4 controls fail
        assert nist["controls_failed"] == 4
        assert nist["controls_passed"] == 0
