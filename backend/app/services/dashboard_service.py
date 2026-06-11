import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.models.scan import Scan, ScanResult, ScanFinding, ScoreHistory
from app.models.organization import Asset
from app.engine.scoring_engine import ScoringEngine, NA_SCORE, NA_GRADE, NA_RISK
from app.data.compliance_mappings import MATURITY_LEVELS
from app.scanners.base import MODULE_STATUS_COMPLETED

logger = logging.getLogger(__name__)


class DashboardService:
    def __init__(self):
        self.scoring_engine = ScoringEngine()

    def get_overview(self, db: Session, user_id: str) -> Dict[str, Any]:
        scans = db.query(Scan).filter(Scan.created_by == user_id).all()
        completed_scans = [s for s in scans if s.status == "completed"]
        results = (
            db.query(ScanResult)
            .join(Scan)
            .filter(Scan.created_by == user_id)
            .all()
        )

        total_findings = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
        for result in results:
            if result.status != MODULE_STATUS_COMPLETED:
                continue
            findings = db.query(ScanFinding).filter(ScanFinding.scan_result_id == result.id).all()
            for f in findings:
                if f.severity in total_findings:
                    total_findings[f.severity] += 1

        scores = [r.score for r in results if r.score is not None and r.status == MODULE_STATUS_COMPLETED]
        has_data = len(completed_scans) > 0 and len(scores) > 0
        avg_score = round(sum(scores) / len(scores), 2) if scores else (NA_SCORE if not has_data else 0)
        total_assets = db.query(Asset).count()

        latest_scan = db.query(Scan).filter(
            Scan.created_by == user_id
        ).order_by(desc(Scan.completed_at)).first()

        maturity_level = "Not Assessed"
        maturity_score = 0.0
        if latest_scan and latest_scan.maturity_level:
            maturity_level = latest_scan.maturity_level
            ml = next((m for m in MATURITY_LEVELS if m["name"] == latest_scan.maturity_level), None)
            maturity_score = ml["min_score"] if ml else 0

        if not has_data:
            return {
                "overall_score": NA_SCORE,
                "overall_grade": NA_GRADE,
                "total_assets": total_assets,
                "total_scans": len(completed_scans),
                "critical_findings": 0,
                "high_findings": 0,
                "medium_findings": 0,
                "low_findings": 0,
                "risk_level": NA_RISK,
                "maturity_level": maturity_level,
                "maturity_score": maturity_score,
                "compliance_coverage": None,
            }

        return {
            "overall_score": avg_score,
            "overall_grade": self.scoring_engine.calculate_grade(avg_score),
            "total_assets": total_assets,
            "total_scans": len(completed_scans),
            "critical_findings": total_findings["CRITICAL"],
            "high_findings": total_findings["HIGH"],
            "medium_findings": total_findings["MEDIUM"],
            "low_findings": total_findings["LOW"],
            "risk_level": self.scoring_engine.calculate_risk_level(avg_score, total_findings),
            "maturity_level": maturity_level,
            "maturity_score": maturity_score,
            "compliance_coverage": None,
        }

    def get_module_scores(self, db: Session, user_id: str) -> List[Dict[str, Any]]:
        modules = ["web", "ssl", "email", "dns", "cloud"]
        module_data = []

        for module in modules:
            results = (
                db.query(ScanResult)
                .join(Scan)
                .filter(Scan.created_by == user_id, ScanResult.module == module)
                .order_by(desc(ScanResult.id))
                .limit(1)
                .all()
            )

            if results:
                result = results[0]
                findings = db.query(ScanFinding).filter(ScanFinding.scan_result_id == result.id).all()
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
        heatmap = []
        results = (
            db.query(ScanResult)
            .join(Scan)
            .filter(Scan.created_by == user_id)
            .all()
        )

        category_severity = {}
        for result in results:
            findings = db.query(ScanFinding).filter(ScanFinding.scan_result_id == result.id).all()
            for f in findings:
                cat = f.category or "Uncategorized"
                if cat not in category_severity:
                    category_severity[cat] = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
                if not f.is_passed and f.severity in category_severity[cat]:
                    category_severity[cat][f.severity] += 1

        for category, sevs in category_severity.items():
            total = sum(sevs.values())
            if total > 0:
                impact = (sevs["CRITICAL"] * 4 + sevs["HIGH"] * 3 + sevs["MEDIUM"] * 2 + sevs["LOW"]) / (total * 4) * 100
                heatmap.append({
                    "category": category,
                    "critical": sevs["CRITICAL"],
                    "high": sevs["HIGH"],
                    "medium": sevs["MEDIUM"],
                    "low": sevs["LOW"],
                    "total": total,
                    "impact_score": round(impact, 2),
                })

        return sorted(heatmap, key=lambda x: x["impact_score"], reverse=True)
