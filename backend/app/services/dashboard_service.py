import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.models.scan import Scan, ScanResult, ScanFinding, ScoreHistory
from app.models.organization import Asset
from app.engine.scoring_engine import ScoringEngine, NA_SCORE, NA_GRADE, NA_RISK
from app.engine.compliance_engine import ComplianceEngine
from app.data.compliance_mappings import MATURITY_LEVELS
from app.scanners.base import MODULE_STATUS_COMPLETED

logger = logging.getLogger(__name__)


class DashboardService:
    def __init__(self):
        self.scoring_engine = ScoringEngine()
        self.compliance_engine = ComplianceEngine()

    def get_overview(self, db: Session, user_id: str) -> Dict[str, Any]:
        latest_scan = (
            db.query(Scan)
            .filter(
                Scan.created_by == user_id,
                Scan.status.in_(["completed", "partial"]),
                Scan.overall_score.isnot(None),
            )
            .order_by(desc(Scan.completed_at))
            .first()
        )

        total_scans = db.query(Scan).filter(
            Scan.created_by == user_id,
            Scan.status == "completed",
        ).count()

        from app.models.organization import OrganizationMember
        org_member = (
            db.query(OrganizationMember)
            .filter(OrganizationMember.user_id == user_id)
            .first()
        )
        if org_member:
            total_assets = db.query(Asset).filter(Asset.org_id == org_member.org_id).count()
        else:
            total_assets = (
                db.query(Scan.target_value)
                .filter(
                    Scan.created_by == user_id,
                    Scan.status == "completed",
                )
                .distinct()
                .count()
            )

        if not latest_scan:
            return {
                "overall_score": NA_SCORE,
                "overall_grade": NA_GRADE,
                "total_assets": total_assets,
                "total_scans": total_scans,
                "critical_findings": 0,
                "high_findings": 0,
                "medium_findings": 0,
                "low_findings": 0,
                "risk_level": NA_RISK,
                "maturity_level": "Not Assessed",
                "maturity_score": 0.0,
                "compliance_coverage": None,
            }

        # Use the latest scan's stored overall values (computed by scoring engine with proper weights)
        overall_score = latest_scan.overall_score
        overall_grade = latest_scan.overall_grade
        risk_level = latest_scan.risk_level or NA_RISK

        # Count findings across all scans for this user (matches findings page)
        total_findings = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
        severity_rows = (
            db.query(ScanFinding.severity, func.count(ScanFinding.id))
            .join(ScanResult, ScanFinding.scan_result_id == ScanResult.id)
            .join(Scan, ScanResult.scan_id == Scan.id)
            .filter(Scan.created_by == user_id)
            .group_by(ScanFinding.severity)
            .all()
        )
        for sev, cnt in severity_rows:
            if sev in total_findings:
                total_findings[sev] = cnt

        # Maturity from scan record
        maturity_level = latest_scan.maturity_level or "Not Assessed"
        maturity_score = 0.0
        if latest_scan.maturity_level:
            ml = next(
                (m for m in MATURITY_LEVELS if m["name"] == latest_scan.maturity_level),
                None,
            )
            maturity_score = ml["min_score"] if ml else 0

        # Compliance: run engine against latest scan's module results
        compliance_coverage = None
        try:
            module_results = self._build_module_results(db, scan_results)
            if module_results:
                compliance = self.compliance_engine.map_findings(module_results)
                frameworks = compliance.get("frameworks", {})
                pcts = []
                for c in frameworks.values():
                    if isinstance(c, dict):
                        pct = c.get("coverage_pct") or c.get("coverage_percentage")
                    elif isinstance(c, (int, float)):
                        pct = float(c)
                    else:
                        continue
                    if pct is not None:
                        pcts.append(float(pct))
                if pcts:
                    compliance_coverage = round(sum(pcts) / len(pcts), 1)
        except Exception as e:
            logger.warning(f"Compliance calculation failed for dashboard: {e}")

        return {
            "overall_score": overall_score,
            "overall_grade": overall_grade,
            "total_assets": total_assets,
            "total_scans": total_scans,
            "critical_findings": total_findings.get("CRITICAL", 0),
            "high_findings": total_findings.get("HIGH", 0),
            "medium_findings": total_findings.get("MEDIUM", 0),
            "low_findings": total_findings.get("LOW", 0),
            "risk_level": risk_level,
            "maturity_level": maturity_level,
            "maturity_score": maturity_score,
            "compliance_coverage": compliance_coverage,
        }

    def get_module_scores(self, db: Session, user_id: str) -> List[Dict[str, Any]]:
        modules = ["web", "ssl", "email", "dns", "cloud"]
        module_data = []

        for module in modules:
            result = (
                db.query(ScanResult)
                .join(Scan)
                .filter(
                    Scan.created_by == user_id,
                    ScanResult.module == module,
                    Scan.status.in_(["completed", "partial"]),
                )
                .order_by(desc(ScanResult.id))
                .first()
            )

            if result:
                findings = (
                    db.query(ScanFinding)
                    .filter(ScanFinding.scan_result_id == result.id)
                    .all()
                )
                failed = len([f for f in findings if not f.is_passed])
                score = result.score if result.status == MODULE_STATUS_COMPLETED else NA_SCORE
                grade = result.grade if result.status == MODULE_STATUS_COMPLETED else NA_GRADE
                risk = result.risk_level or NA_RISK
                module_data.append({
                    "module": module,
                    "status": result.status,
                    "score": score,
                    "grade": grade,
                    "risk_level": risk,
                    "findings_count": len(findings) if result.status == MODULE_STATUS_COMPLETED else 0,
                    "failed_findings": failed if result.status == MODULE_STATUS_COMPLETED else 0,
                })
            else:
                module_data.append({
                    "module": module,
                    "status": "not_assessed",
                    "score": NA_SCORE,
                    "grade": NA_GRADE,
                    "risk_level": NA_RISK,
                    "findings_count": 0,
                    "failed_findings": 0,
                })

        return module_data

    def get_trends(self, db: Session, user_id: str, days: int = 90) -> List[Dict[str, Any]]:
        cutoff = datetime.utcnow() - timedelta(days=days)
        history = (
            db.query(ScoreHistory)
            .join(Scan)
            .filter(
                Scan.created_by == user_id,
                ScoreHistory.created_at >= cutoff,
            )
            .order_by(ScoreHistory.created_at)
            .all()
        )

        trends = []
        seen_dates = set()
        for h in history:
            date_key = h.created_at.strftime("%Y-%m-%d")
            if date_key in seen_dates:
                continue
            seen_dates.add(date_key)
            trends.append({
                "date": date_key,
                "score": h.score,
                "grade": h.grade,
                "risk_level": h.risk_level,
                "delta": h.score_delta,
            })

        return trends

    def get_risk_heatmap(self, db: Session, user_id: str) -> List[Dict[str, Any]]:
        latest_completed = (
            db.query(Scan)
            .filter(
                Scan.created_by == user_id,
                Scan.status.in_(["completed", "partial"]),
            )
            .order_by(desc(Scan.completed_at))
            .first()
        )

        if not latest_completed:
            return []

        module_severity: Dict[str, Dict[str, int]] = {}
        results = (
            db.query(ScanResult)
            .filter(ScanResult.scan_id == latest_completed.id)
            .all()
        )

        for result in results:
            if result.status != MODULE_STATUS_COMPLETED:
                continue
            findings = (
                db.query(ScanFinding)
                .filter(ScanFinding.scan_result_id == result.id)
                .all()
            )
            for f in findings:
                if not f.is_passed:
                    module = result.module
                    if module not in module_severity:
                        module_severity[module] = {
                            "CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0
                        }
                    sev = f.severity.upper()
                    if sev in module_severity[module]:
                        module_severity[module][sev] += 1

        heatmap = []
        for module, sevs in module_severity.items():
            total = sum(sevs.values())
            if total > 0:
                impact = (
                    sevs.get("CRITICAL", 0) * 4
                    + sevs.get("HIGH", 0) * 3
                    + sevs.get("MEDIUM", 0) * 2
                    + sevs.get("LOW", 0)
                ) / (total * 4) * 100
                heatmap.append({
                    "category": module.capitalize(),
                    "critical": sevs.get("CRITICAL", 0),
                    "high": sevs.get("HIGH", 0),
                    "medium": sevs.get("MEDIUM", 0),
                    "low": sevs.get("LOW", 0),
                    "total": total,
                    "impact_score": round(impact, 2),
                })

        return sorted(heatmap, key=lambda x: x["impact_score"], reverse=True)

    def _build_module_results(self, db: Session, scan_results: list) -> Dict[str, Any]:
        from app.scanners.base import ScanResult as SR, ScanFinding as SF

        results = {}
        for sr in scan_results:
            findings = (
                db.query(ScanFinding)
                .filter(ScanFinding.scan_result_id == sr.id)
                .all()
            )
            scan_findings = [
                SF(
                    id=f.finding_id or f.id,
                    title=f.title,
                    description=f.description or "",
                    severity=f.severity,
                    category=f.category or "",
                    remediation=f.remediation or "",
                    cvss_score=f.cvss_score,
                    is_passed=bool(f.is_passed),
                    evidence=f.evidence,
                    impact=f.impact,
                    affected_asset=f.affected_asset,
                    references=f.references,
                )
                for f in findings
            ]
            results[sr.module] = SR(
                module=sr.module,
                status=sr.status,
                score=sr.score or 0,
                grade=sr.grade or "F",
                risk_level=sr.risk_level or "unknown",
                findings=scan_findings,
                summary=sr.summary or "",
            )
        return results
