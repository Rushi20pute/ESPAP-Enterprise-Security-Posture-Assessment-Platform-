import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from app.scanners.base import ScanResult, MODULE_STATUS_COMPLETED
from app.data.compliance_mappings import MATURITY_LEVELS

logger = logging.getLogger(__name__)


class ExecutiveSummaryEngine:
    def generate(
        self,
        scan_id: str,
        target_value: str,
        target_type: str,
        overall_score: Optional[float],
        overall_grade: str,
        risk_level: str,
        module_results: Dict[str, ScanResult],
        severity_counts: Dict[str, int],
        compliance: Dict[str, Any],
        top_risks: List[str],
        recommendations: List[Dict[str, Any]],
        maturity: Dict[str, Any],
        scan_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        total = sum(severity_counts.values()) if severity_counts else 0
        failed = sum(
            1
            for r in module_results.values()
            if r.status == MODULE_STATUS_COMPLETED
            for f in r.findings
            if not f.is_passed
        )

        completed = sum(1 for r in module_results.values() if r.status == MODULE_STATUS_COMPLETED)
        total_mods = len(module_results)

        return {
            "scan_id": scan_id,
            "target": target_value,
            "target_type": target_type,
            "assessment_date": scan_date.isoformat() if scan_date else datetime.utcnow().isoformat(),
            "generated_at": datetime.utcnow().isoformat(),

            "overall_grade": overall_grade,
            "overall_score": overall_score,
            "risk_level": risk_level,

            "security_maturity": maturity,
            "total_findings": total,
            "failed_findings": failed,
            "passed_findings": total - failed,
            "findings_by_severity": severity_counts,
            "affected_layers": completed,

            "top_risks": top_risks[:10],
            "key_recommendations": recommendations[:10],

            "compliance_summary": {
                "overall_coverage": self._avg_coverage(compliance),
                "frameworks": compliance.get("frameworks", {}) if compliance else {},
            },

            "module_breakdown": self._module_breakdown(module_results),
        }

    def _avg_coverage(self, compliance: Dict[str, Any]) -> float:
        frameworks = compliance.get("frameworks", {}) if compliance else {}
        if not frameworks:
            return 0.0
        vals = []
        for c in frameworks.values():
            if isinstance(c, dict):
                pct = c.get("coverage_pct") or c.get("coverage_percentage")
            elif isinstance(c, (int, float)):
                pct = float(c)
            else:
                continue
            if pct is not None:
                vals.append(float(pct))
        return round(sum(vals) / len(vals), 2) if vals else 0.0

    def _module_breakdown(self, module_results: Dict[str, ScanResult]) -> List[Dict]:
        breakdown = []
        for module, result in module_results.items():
            if result.status == MODULE_STATUS_COMPLETED:
                breakdown.append({
                    "module": module,
                    "score": result.score,
                    "grade": result.grade or "N/A",
                    "risk_level": result.risk_level or "unknown",
                    "findings_count": len(result.findings),
                })
        return breakdown
