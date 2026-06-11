import pytest
from app.engine.maturity_engine import MaturityEngine


class TestMaturityEngine:
    def setup_method(self):
        self.engine = MaturityEngine()

    def test_optimized_level(self):
        maturity = self.engine.calculate_maturity(
            score=95, total_findings=10, failed_findings=1,
            compliance_coverage={"nist_csf": {"coverage_percentage": 95}},
            affected_layers=0,
        )
        assert maturity["level"] == 5
        assert maturity["name"] == "Optimized"

    def test_initial_level(self):
        maturity = self.engine.calculate_maturity(
            score=10, total_findings=50, failed_findings=45,
            compliance_coverage={"nist_csf": {"coverage_percentage": 10}},
            affected_layers=5,
        )
        assert maturity["level"] == 1
        assert maturity["name"] == "Initial"

    def test_defined_level(self):
        maturity = self.engine.calculate_maturity(
            score=60, total_findings=20, failed_findings=8,
            compliance_coverage={"nist_csf": {"coverage_percentage": 60}},
            affected_layers=2,
        )
        assert 2 <= maturity["level"] <= 4
        assert maturity["progress_to_next"] >= 0

    def test_progress_calculation(self):
        maturity = self.engine.calculate_maturity(
            score=80, total_findings=10, failed_findings=2,
            compliance_coverage={"nist_csf": {"coverage_percentage": 80}},
            affected_layers=1,
        )
        assert 0 <= maturity["progress_to_next"] <= 100

    def test_all_levels_present(self):
        maturity = self.engine.calculate_maturity(
            score=50, total_findings=30, failed_findings=15,
            compliance_coverage={"nist_csf": {"coverage_percentage": 50}},
            affected_layers=3,
        )
        assert maturity["level"] >= 1
        assert maturity["level"] <= 5
        assert maturity["name"] in ["Initial", "Developing", "Defined", "Managed", "Optimized"]

    def test_confidence_low_caps_to_initial(self):
        maturity = self.engine.calculate_maturity(
            score=95, total_findings=10, failed_findings=1,
            compliance_coverage={"nist_csf": {"coverage_percentage": 95}},
            affected_layers=0,
            confidence_pct=20.0,
        )
        assert maturity["name"] == "Initial"

    def test_confidence_medium_caps_to_developing(self):
        maturity = self.engine.calculate_maturity(
            score=95, total_findings=10, failed_findings=1,
            compliance_coverage={"nist_csf": {"coverage_percentage": 95}},
            affected_layers=0,
            confidence_pct=40.0,
        )
        assert maturity["name"] == "Developing"

    def test_confidence_high_no_cap(self):
        maturity = self.engine.calculate_maturity(
            score=95, total_findings=10, failed_findings=1,
            compliance_coverage={"nist_csf": {"coverage_percentage": 95}},
            affected_layers=0,
            confidence_pct=80.0,
        )
        assert maturity["name"] == "Optimized"

    def test_confidence_moderate_caps_to_defined(self):
        maturity = self.engine.calculate_maturity(
            score=95, total_findings=10, failed_findings=1,
            compliance_coverage={"nist_csf": {"coverage_percentage": 95}},
            affected_layers=0,
            confidence_pct=60.0,
        )
        assert maturity["name"] == "Defined"

    def test_confidence_none_no_cap(self):
        maturity = self.engine.calculate_maturity(
            score=95, total_findings=10, failed_findings=1,
            compliance_coverage={"nist_csf": {"coverage_percentage": 95}},
            affected_layers=0,
            confidence_pct=None,
        )
        assert maturity["name"] == "Optimized"
