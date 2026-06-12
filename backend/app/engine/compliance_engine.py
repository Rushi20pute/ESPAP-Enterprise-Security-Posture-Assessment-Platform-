import logging
from typing import Dict, List, Any, Set, Tuple
from app.scanners.base import ScanResult, ScanFinding
from app.data.compliance_mappings import COMPLIANCE_MAPPINGS, FRAMEWORK_INFO

logger = logging.getLogger(__name__)

FRAMEWORK_KEYS = ["nist_csf", "cis", "owasp", "iso27001"]


class ComplianceEngine:
    def map_findings(self, module_results: Dict[str, ScanResult]) -> Dict[str, Any]:
        findings_mapped = []
        framework_control_states: Dict[str, Dict[str, bool]] = {
            fw: {} for fw in FRAMEWORK_KEYS
        }

        for module_name, result in module_results.items():
            if result.status not in ("completed", "partial"):
                continue
            module_mappings = COMPLIANCE_MAPPINGS.get(module_name, {})
            for finding in result.findings:
                matched = self._match_finding(finding, module_mappings)
                if matched is not None:
                    title_match, controls = matched
                    fm = FindingMapping(
                        finding_id=finding.id,
                        title=finding.title,
                        severity=finding.severity,
                        module=module_name,
                        mappings=controls,
                        is_passed=bool(finding.is_passed),
                    )
                    findings_mapped.append(fm.to_dict())

                    for framework, ctrls in controls.items():
                        if framework not in framework_control_states:
                            continue
                        for c in ctrls:
                            cid = c["id"]
                            existing = framework_control_states[framework].get(cid)
                            if existing is None:
                                framework_control_states[framework][cid] = bool(finding.is_passed)
                            elif existing:
                                framework_control_states[framework][cid] = bool(finding.is_passed)
                else:
                    findings_mapped.append(
                        FindingMapping(
                            finding_id=finding.id,
                            title=finding.title,
                            severity=finding.severity,
                            module=module_name,
                            mappings={},
                            is_passed=bool(finding.is_passed),
                        ).to_dict()
                    )

        coverage = self._calculate_coverage(framework_control_states)
        mapped_total = sum(len(states) for states in framework_control_states.values())
        passed_total = sum(
            sum(1 for v in states.values() if v)
            for states in framework_control_states.values()
        )
        missing_total = mapped_total - passed_total

        frameworks_formatted = {}
        for fw_key, info in FRAMEWORK_INFO.items():
            c = coverage.get(fw_key, {})
            frameworks_formatted[fw_key] = {
                "name": info["name"],
                "version": info["version"],
                "status": c.get("status", "not_assessed"),
                "passed": c.get("controls_passed", 0),
                "failed": c.get("controls_failed", 0),
                "total": c.get("total_controls_mapped", 0),
                "coverage_pct": c.get("coverage_percentage"),
            }

        avg_pcts = [
            c["coverage_percentage"]
            for c in coverage.values()
            if c.get("coverage_percentage") is not None
        ]
        avg_coverage_pct = round(sum(avg_pcts) / len(avg_pcts), 1) if avg_pcts else None

        return {
            "frameworks": frameworks_formatted,
            "coverage": {
                "coverage_pct": avg_coverage_pct,
                "controls_mapped": mapped_total,
                "controls_passed": passed_total,
            },
            "controls_mapped": mapped_total,
            "controls_passed": passed_total,
            "controls_missing": missing_total,
            "findings_mapped": findings_mapped,
            "summary": self._generate_summary(coverage),
        }

    def get_finding_mappings(self, finding: ScanFinding, module: str) -> Dict[str, List[Dict]]:
        module_mappings = COMPLIANCE_MAPPINGS.get(module, {})
        matched = self._match_finding(finding, module_mappings)
        return matched[1] if matched else {}

    def _match_finding(
        self, finding: ScanFinding, module_mappings: Dict
    ) -> Tuple[str, Dict] | None:
        for finding_title, controls in module_mappings.items():
            title_lower = finding_title.lower()
            if title_lower in finding.title.lower():
                return finding_title, controls
        return None

    def _calculate_coverage(self, framework_control_states: Dict[str, Dict[str, bool]]) -> Dict[str, Any]:
        coverage = {}
        for framework, info in FRAMEWORK_INFO.items():
            states = framework_control_states.get(framework, {})
            total = len(states)
            passed = sum(1 for v in states.values() if v)
            failed = total - passed

            if total == 0:
                coverage[framework] = {
                    "name": info["name"],
                    "version": info["version"],
                    "total_controls_mapped": 0,
                    "controls_passed": 0,
                    "controls_failed": 0,
                    "coverage_percentage": None,
                    "status": "not_assessed",
                }
            else:
                pct = round((passed / total * 100), 2)
                status = "compliant" if pct >= 80 else "at_risk" if pct >= 50 else "non_compliant"
                coverage[framework] = {
                    "name": info["name"],
                    "version": info["version"],
                    "total_controls_mapped": total,
                    "controls_passed": passed,
                    "controls_failed": failed,
                    "coverage_percentage": pct,
                    "status": status,
                }
        return coverage

    def _generate_summary(self, coverage: Dict) -> str:
        percentages = []
        for c in coverage.values():
            pct = c.get("coverage_percentage")
            if pct is not None:
                percentages.append(pct)
        if not percentages:
            return "No controls were assessed — compliance mapping not available."
        avg = sum(percentages) / len(percentages) if percentages else 0
        if avg >= 80:
            return "Strong compliance coverage across all frameworks"
        elif avg >= 60:
            return "Moderate compliance coverage; improvements recommended"
        elif avg >= 40:
            return "Below average compliance coverage; significant remediation needed"
        else:
            return "Weak compliance coverage; urgent remediation required"


class FindingMapping:
    def __init__(self, finding_id: str, title: str, severity: str, module: str,
                 mappings: Dict, is_passed: bool):
        self.finding_id = finding_id
        self.title = title
        self.severity = severity
        self.module = module
        self.mappings = mappings
        self.is_passed = is_passed

    def to_dict(self) -> Dict:
        return {
            "finding_id": self.finding_id,
            "title": self.title,
            "severity": self.severity,
            "module": self.module,
            "mappings": self.mappings,
            "is_passed": self.is_passed,
        }
