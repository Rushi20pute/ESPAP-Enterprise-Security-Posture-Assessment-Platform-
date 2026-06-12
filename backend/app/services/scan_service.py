import logging
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.scan import Scan, ScanResult, ScanFinding, HistoricalScan, ScoreHistory
from app.schemas.scan import ScanCreateRequest
from app.database import get_db
from app.engine.scanner_engine import ScannerEngine
from app.scanners.base import detect_target_type

logger = logging.getLogger(__name__)


class ScanService:
    def __init__(self):
        self.scanner_engine = ScannerEngine()

    def create_scan(self, db: Session, request: ScanCreateRequest, user_id: str) -> Scan:
        target_type = request.target_type
        if target_type == "auto":
            target_type = detect_target_type(request.target_value)

        scan = Scan(
            id=str(uuid.uuid4()),
            target_type=target_type,
            target_value=request.target_value,
            scan_type=request.scan_type or "full",
            status="pending",
            created_by=user_id,
        )
        db.add(scan)
        db.commit()
        db.refresh(scan)
        return scan

    async def execute_scan(self, scan_id: str) -> Dict[str, Any]:
        db = next(get_db())
        try:
            scan = db.query(Scan).filter(Scan.id == scan_id).first()
            if not scan:
                logger.error(f"Scan {scan_id} not found for execution")
                return {"error": "Scan not found"}

            modules = self._get_modules_for_scan(scan.scan_type, scan.target_type)
            result = await self.scanner_engine.run_scan(scan, db, modules)

            self._save_historical_snapshot(db, scan, result)
            return result
        except Exception as e:
            logger.exception(f"Scan {scan_id} unexpected exception: {e}")
            try:
                scan = db.query(Scan).filter(Scan.id == scan_id).first()
                if scan and scan.status not in ("completed", "failed", "partial", "cancelled"):
                    scan.status = "failed"
                    scan.error_message = f"{type(e).__name__}: {e}"
                    db.commit()
            except Exception:
                pass
            return {"error": str(e)}
        finally:
            db.close()

    def get_scan(self, db: Session, scan_id: str) -> Optional[Scan]:
        return db.query(Scan).filter(Scan.id == scan_id).first()

    def get_user_scans(self, db: Session, user_id: str, skip: int = 0, limit: int = 20) -> List[Scan]:
        return (
            db.query(Scan)
            .filter(Scan.created_by == user_id)
            .order_by(desc(Scan.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_scan_results(self, db: Session, scan_id: str) -> List[ScanResult]:
        return db.query(ScanResult).filter(ScanResult.scan_id == scan_id).all()

    def get_scan_findings(self, db: Session, scan_result_id: str) -> List[ScanFinding]:
        return db.query(ScanFinding).filter(ScanFinding.scan_result_id == scan_result_id).all()

    def get_scan_summary(self, db: Session, user_id: Optional[str] = None) -> Dict[str, Any]:
        query = db.query(Scan)
        if user_id:
            query = query.filter(Scan.created_by == user_id)

        total = query.count()
        completed = query.filter(Scan.status == "completed").count()
        failed = query.filter(Scan.status == "failed").count()
        recent = query.order_by(desc(Scan.created_at)).limit(5).all()

        critical_findings = 0
        high_findings = 0
        scores = []

        all_scans = query.all()
        for s in all_scans:
            if s.overall_score is not None:
                scores.append(s.overall_score)
            scan_results = db.query(ScanResult).filter(ScanResult.scan_id == s.id).all()
            for sr in scan_results:
                findings = db.query(ScanFinding).filter(ScanFinding.scan_result_id == sr.id).all()
                for f in findings:
                    if f.severity == "CRITICAL":
                        critical_findings += 1
                    elif f.severity == "HIGH":
                        high_findings += 1

        avg_score = round(sum(scores) / len(scores), 2) if scores else None

        return {
            "total_scans": total,
            "completed_scans": completed,
            "failed_scans": failed,
            "critical_findings": critical_findings,
            "high_findings": high_findings,
            "average_score": avg_score,
            "recent_scans": [
                {
                    "id": str(s.id),
                    "target": s.target_value,
                    "type": s.target_type,
                    "status": s.status,
                    "score": s.overall_score,
                    "grade": s.overall_grade,
                    "created_at": s.created_at.isoformat() if s.created_at else None,
                }
                for s in recent
            ],
        }

    def get_trend_data(self, db: Session, user_id: str, days: int = 90) -> List[Dict[str, Any]]:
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
        seen = set()
        for h in history:
            date_key = h.created_at.strftime("%Y-%m-%d")
            if date_key in seen:
                continue
            seen.add(date_key)
            trends.append({
                "date": date_key,
                "score": h.score,
                "grade": h.grade,
                "risk_level": h.risk_level,
                "delta": h.score_delta,
            })

        return trends

    def _get_modules_for_scan(self, scan_type: str, target_type: str) -> List[str]:
        if scan_type == "quick" and target_type == "domain":
            return ["web", "ssl"]
        if scan_type != "full":
            return [scan_type]
        return self.scanner_engine._detect_modules(target_type)

    def _save_historical_snapshot(self, db: Session, scan: Scan, result: Dict[str, Any]):
        if scan.status in ("failed", "cancelled"):
            return

        latest = (
            db.query(Scan)
            .filter(
                Scan.target_value == scan.target_value,
                Scan.status.in_(["completed", "partial"]),
                Scan.id != scan.id,
            )
            .order_by(desc(Scan.completed_at))
            .first()
        )

        if latest:
            delta = 0.0
            if result.get("overall_score") is not None and latest.overall_score is not None:
                delta = round(result["overall_score"] - latest.overall_score, 2)

            historical = HistoricalScan(
                id=str(uuid.uuid4()),
                scan_id=scan.id,
                previous_scan_id=latest.id,
                score_delta=delta,
                grade_change=f"{result.get('overall_grade', 'N/A')} from {latest.overall_grade or 'N/A'}",
            )
            db.add(historical)
            db.commit()
