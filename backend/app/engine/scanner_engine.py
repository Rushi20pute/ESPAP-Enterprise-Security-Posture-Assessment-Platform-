import asyncio
import logging
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session

from app.scanners.base import (
    BaseScanner, ScanResult, ScanFinding,
    MODULE_STATUS_COMPLETED, MODULE_STATUS_FAILED, MODULE_STATUS_SKIPPED, MODULE_STATUS_NOT_APPLICABLE,
    ASSESSMENT_COMPLETED, ASSESSMENT_PARTIAL, ASSESSMENT_FAILED,
    make_failure_finding, make_not_applicable_finding, classify_assessment_state,
)
from app.scanners.web.web_scanner import WebSecurityScanner
from app.scanners.ssl.ssl_scanner import SSLScanner
from app.scanners.email.email_scanner import EmailSecurityScanner
from app.scanners.dns.dns_scanner import DNSSecurityScanner
from app.scanners.cloud.cloud_scanner import CloudSecurityScanner
from app.engine.scoring_engine import ScoringEngine, ConfidenceEngine, NA_SCORE, NA_GRADE, NA_RISK
from app.engine.compliance_engine import ComplianceEngine
from app.engine.maturity_engine import MaturityEngine
from app.engine.recommendation_engine import RecommendationEngine
from app.models.scan import Scan, ScanResult as ScanResultModel, ScanFinding as ScanFindingModel, ScoreHistory
from app.models.organization import Asset, OrganizationMember
from app.config import settings

logger = logging.getLogger(__name__)

NOT_APPLICABLE_MODULES = {
    "ip": ["email", "dns", "cloud"],
    "url": ["email", "dns", "cloud"],
    "domain": [],
    "cloud": ["web", "ssl", "email", "dns"],
}


class ScannerEngine:
    def __init__(self):
        self.scoring_engine = ScoringEngine()
        self.compliance_engine = ComplianceEngine()
        self.maturity_engine = MaturityEngine()
        self.recommendation_engine = RecommendationEngine()
        self.confidence_engine = ConfidenceEngine()
        self.active_scans: Dict[str, asyncio.Task] = {}

    def get_scanner(self, module: str, target: str, options: dict) -> BaseScanner:
        scanners = {
            "web": WebSecurityScanner,
            "ssl": SSLScanner,
            "email": EmailSecurityScanner,
            "dns": DNSSecurityScanner,
            "cloud": CloudSecurityScanner,
        }
        scanner_class = scanners.get(module)
        if not scanner_class:
            raise ValueError(f"Unknown scanner module: {module}")
        return scanner_class(target, options)

    async def run_scan(
        self, scan: Scan, db: Session, modules: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        if modules is None:
            modules = self._detect_modules(scan.target_type)

        scan.status = "running"
        scan.started_at = datetime.utcnow()
        db.commit()

        try:
            na_modules = NOT_APPLICABLE_MODULES.get(scan.target_type, [])
            active_modules = [m for m in modules if m not in na_modules]
            skipped_modules = [m for m in na_modules if m in modules]

            module_results = await self._run_modules(scan.target_value, active_modules, scan.id)

            for na_mod in skipped_modules:
                module_results[na_mod] = self._make_not_applicable_result(na_mod, scan.target_value)

            for module_name, result in module_results.items():
                self._save_result(db, scan.id, module_name, result)

            confidence = self.confidence_engine.calculate(module_results)
            confidence_pct = confidence["confidence_percentage"]

            overall = self.scoring_engine.calculate_overall(module_results, confidence_pct=confidence_pct)
            assessment_state = overall["assessment_state"]

            compliance = {}
            recommendations = []
            maturity = self._default_maturity()
            top_risks = []

            if overall["score"] is not None:
                compliance = self.compliance_engine.map_findings(module_results)
                recommendations = self.recommendation_engine.generate_recommendations(
                    module_results, overall["score"]
                )
                top_risks = self.recommendation_engine.generate_top_risks(module_results)

                sev_counts = overall["findings_by_severity"]
                failed = sev_counts.get("CRITICAL", 0) + sev_counts.get("HIGH", 0) + \
                         sev_counts.get("MEDIUM", 0) + sev_counts.get("LOW", 0)

                maturity = self.maturity_engine.calculate_maturity(
                    score=overall["score"],
                    total_findings=overall["total_findings"],
                    failed_findings=failed,
                    compliance_coverage=compliance.get("frameworks", {}),
                    affected_layers=len(overall.get("affected_layers", set())),
                    confidence_pct=confidence_pct,
                    failed_modules=overall.get("failed_modules", 0),
                    total_modules=overall.get("total_applicable_modules", 0),
                )

            if assessment_state == ASSESSMENT_COMPLETED:
                scan.status = "completed"
            elif assessment_state == ASSESSMENT_PARTIAL:
                scan.status = "partial"
            elif assessment_state == ASSESSMENT_FAILED:
                scan.status = "failed"
                scan.error_message = "All assessment modules failed to complete."
            else:
                scan.status = "completed"
            scan.completed_at = datetime.utcnow()
            scan.overall_score = overall["score"]
            scan.overall_grade = overall["grade"]
            scan.risk_level = overall["risk_level"]
            scan.maturity_level = maturity.get("name") if maturity else None
            db.commit()

            if overall["score"] is not None:
                self._save_score_history(db, scan, overall, maturity)
                self._update_asset_risk(db, scan, overall["score"])

            return {
                "scan_id": scan.id,
                "assessment_state": assessment_state,
                "overall_score": overall["score"],
                "overall_grade": overall["grade"],
                "risk_level": overall["risk_level"],
                "maturity": maturity,
                "confidence": confidence,
                "module_results": {
                    m: {
                        "score": r.score,
                        "grade": r.grade,
                        "risk_level": r.risk_level,
                        "findings_count": len(r.findings),
                        "status": r.status,
                    }
                    for m, r in module_results.items()
                },
                "compliance": compliance,
                "recommendations": recommendations[:10],
                "total_findings": overall["total_findings"],
                "findings_by_severity": overall["findings_by_severity"],
            }
        except Exception as e:
            logger.error(f"Scan {scan.id} failed: {e}", exc_info=True)
            scan.status = "failed"
            scan.error_message = f"{type(e).__name__}: {e}"
            scan.completed_at = datetime.utcnow()
            db.commit()
            return {
                "scan_id": scan.id,
                "assessment_state": ASSESSMENT_FAILED,
                "overall_score": NA_SCORE,
                "overall_grade": NA_GRADE,
                "risk_level": NA_RISK,
                "error": str(e),
            }

    def _make_not_applicable_result(self, module: str, target: str) -> ScanResult:
        return ScanResult(
            module=module,
            status=MODULE_STATUS_NOT_APPLICABLE,
            findings=[make_not_applicable_finding(module, target)],
            summary=f"{module.title()} assessment is not applicable for this target type.",
            grade="N/A",
            risk_level="Not Applicable",
        )

    async def _run_modules(self, target: str, modules: List[str], scan_id: str) -> Dict[str, ScanResult]:
        results = {}
        tasks = []
        task_modules = []

        for module in modules:
            try:
                options = {"scan_id": str(scan_id)}
                scanner = self.get_scanner(module, target, options)
                task_modules.append(module)
                tasks.append(self._run_single(scanner, module, target))
            except ValueError:
                results[module] = self._make_failed_result(module, "Unknown scanner module", target)

        if not tasks:
            return results

        completed = await asyncio.gather(*tasks, return_exceptions=True)

        for i, module_name in enumerate(task_modules):
            result = completed[i] if i < len(completed) else None
            if isinstance(result, Exception):
                logger.error(f"Module {module_name} failed: {result}")
                results[module_name] = self._make_failed_result(module_name, str(result), target)
            elif result is None:
                results[module_name] = self._make_failed_result(module_name, "Module returned no result", target)
            elif isinstance(result, ScanResult) and result.status == MODULE_STATUS_FAILED and not result.findings:
                error_text = result.error
                if not error_text:
                    error_text = f"{module_name} module returned failed status without diagnostic information"
                results[module_name] = self._make_failed_result(module_name, error_text, target)
            else:
                results[module_name] = result

        return results

    def _make_failed_result(self, module: str, error: str, target: str) -> ScanResult:
        from app.scanners.base import classify_error
        finding = make_failure_finding(module, error, target)
        reason = classify_error(error)
        return ScanResult(
            module=module,
            status=MODULE_STATUS_FAILED,
            findings=[finding],
            summary=f"{module.title()} assessment failed: {reason}",
            error=error,
            failure_reason=reason,
            error_type=reason,
            grade="N/A",
            risk_level="Unknown",
        )

    async def _run_single(self, scanner: BaseScanner, module: str, target: str) -> ScanResult:
        try:
            return await asyncio.wait_for(
                scanner.scan(),
                timeout=settings.SCAN_TIMEOUT,
            )
        except asyncio.TimeoutError:
            return self._make_failed_result(module, "Scan timeout exceeded", target)

    def _detect_modules(self, target_type: str) -> List[str]:
        mapping = {
            "domain": ["web", "ssl", "email", "dns"],
            "ip": ["web", "ssl"],
            "url": ["web", "ssl"],
            "cloud": ["cloud"],
        }
        return mapping.get(target_type, ["web", "ssl"])

    def _default_maturity(self) -> Dict[str, Any]:
        from app.data.compliance_mappings import MATURITY_LEVELS
        return {
            "level": 0,
            "name": "Not Assessed",
            "score": 0.0,
            "progress_to_next": 0.0,
            "next_level": MATURITY_LEVELS[0]["name"],
            "description": "No assessment data available.",
        }

    def _save_result(self, db: Session, scan_id: str, module: str, result: ScanResult):
        raw = result.raw_data or {}
        if result.status == MODULE_STATUS_FAILED:
            raw["failure_reason"] = result.failure_reason
            raw["error_type"] = result.error_type
            raw["error_message"] = result.error
        db_result = ScanResultModel(
            scan_id=scan_id,
            module=module,
            status=result.status,
            score=result.score,
            grade=result.grade or "N/A",
            risk_level=result.risk_level or "Unknown",
            summary=result.summary,
            raw_data=raw,
        )
        db.add(db_result)
        db.flush()

        for finding in result.findings:
            sev = finding.severity.upper() if finding.severity else "INFO"
            db_finding = ScanFindingModel(
                scan_result_id=db_result.id,
                finding_id=finding.id,
                title=finding.title,
                description=finding.description,
                severity=sev,
                category=finding.category,
                remediation=finding.remediation,
                cvss_score=finding.cvss_score,
                cve_id=finding.cve_id,
                owasp_id=finding.owasp_id,
                compliance_mappings=finding.compliance_mappings,
                is_passed=finding.is_passed,
                evidence=finding.evidence,
                impact=finding.impact,
                affected_asset=finding.affected_asset or "",
                references=finding.references,
            )
            db.add(db_finding)

        db.commit()

    def _save_score_history(self, db: Session, scan: Scan, overall: Dict[str, Any], maturity: Dict[str, Any]):
        if overall["score"] is None:
            return

        previous = (
            db.query(ScoreHistory)
            .filter(ScoreHistory.target_value == scan.target_value)
            .order_by(ScoreHistory.created_at.desc())
            .first()
        )

        prev_score = previous.score if previous else None
        delta = round(overall["score"] - prev_score, 2) if prev_score is not None else None
        sev = overall.get("findings_by_severity", {})

        history = ScoreHistory(
            id=str(uuid.uuid4()),
            target_value=scan.target_value,
            scan_id=scan.id,
            score=overall["score"],
            grade=overall["grade"],
            risk_level=overall["risk_level"],
            maturity_level=maturity["name"] if maturity else None,
            previous_score=prev_score,
            score_delta=delta,
            total_findings=overall["total_findings"],
            critical_findings=sev.get("CRITICAL", 0),
            high_findings=sev.get("HIGH", 0),
        )
        db.add(history)
        db.commit()

    def _update_asset_risk(self, db: Session, scan: Scan, score: float):
        if score is None:
            return

        org_id = self._get_user_org_id(db, scan.created_by)

        asset = (
            db.query(Asset)
            .filter(Asset.value == scan.target_value)
            .order_by(Asset.last_seen.desc())
            .first()
        )
        if asset:
            asset.last_seen = datetime.utcnow()
            asset.last_scan_id = scan.id
            asset.risk_score = round(100 - score, 2)
        else:
            asset = Asset(
                id=str(uuid.uuid4()),
                org_id=org_id,
                asset_type=scan.target_type if scan.target_type in ("domain", "ip", "subdomain", "cloud_account") else "domain",
                value=scan.target_value,
                discovered_at=datetime.utcnow(),
                last_seen=datetime.utcnow(),
                last_scan_id=scan.id,
                risk_score=round(100 - score, 2),
                tags={"source": "scan_auto_discover"},
            )
            db.add(asset)

        scan_results = (
            db.query(ScanResultModel)
            .filter(ScanResultModel.scan_id == scan.id)
            .all()
        )
        for sr in scan_results:
            findings = (
                db.query(ScanFindingModel)
                .filter(ScanFindingModel.scan_result_id == sr.id)
                .all()
            )
            for f in findings:
                if f.affected_asset and f.affected_asset != scan.target_value:
                    child = (
                        db.query(Asset)
                        .filter(Asset.value == f.affected_asset)
                        .first()
                    )
                    if not child:
                        child_type = "subdomain" if "." in f.affected_asset else "ip"
                        child = Asset(
                            id=str(uuid.uuid4()),
                            org_id=org_id,
                            asset_type=child_type,
                            value=f.affected_asset,
                            discovered_at=datetime.utcnow(),
                            last_seen=datetime.utcnow(),
                            last_scan_id=scan.id,
                            tags={"source": "scan_discovery"},
                        )
                        db.add(child)
        db.commit()

    def _get_user_org_id(self, db: Session, user_id: Optional[str]) -> str:
        if user_id:
            member = (
                db.query(OrganizationMember)
                .filter(OrganizationMember.user_id == user_id)
                .first()
            )
            if member:
                return member.org_id
        return "default"
