import logging
import json
import os
import re
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List
from jinja2 import Environment, FileSystemLoader, Template
from sqlalchemy.orm import Session

from app.models.scan import Scan, ScanResult, ScanFinding
from app.models.report import Report as ReportModel
from app.models.organization import Organization
from app.engine.scoring_engine import ScoringEngine, ConfidenceEngine
from app.engine.compliance_engine import ComplianceEngine
from app.engine.maturity_engine import MaturityEngine
from app.engine.recommendation_engine import RecommendationEngine
from app.engine.executive_summary import ExecutiveSummaryEngine
from app.services.report_templates import REPORT_HTML_TEMPLATE
from app.scanners.base import MODULE_STATUS_COMPLETED

logger = logging.getLogger(__name__)

REPORT_TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "..", "templates", "reports")


def sanitize_target(value: str) -> str:
    s = value.lower().strip()
    s = re.sub(r"[^a-z0-9\-\.]", "", s)
    s = re.sub(r"-+", "-", s)
    s = s.strip("-.")
    return s or "unknown"


def build_download_filename(target_value: str, report_type: str, date: Optional[datetime] = None, counter: Optional[int] = None) -> str:
    target = sanitize_target(target_value)
    date_str = (date or datetime.utcnow()).strftime("%Y-%m-%d")
    name = f"espap_{target}_{date_str}"
    if counter and counter > 0:
        name += f"-{counter:03d}"
    return name


class ReportGenerationEngine:
    def __init__(self):
        self.env = Environment(loader=FileSystemLoader(REPORT_TEMPLATES_DIR))
        self.reports_dir = os.path.join(os.path.dirname(__file__), "..", "..", "generated_reports")
        os.makedirs(self.reports_dir, exist_ok=True)
        self.scoring_engine = ScoringEngine()
        self.confidence_engine = ConfidenceEngine()
        self.compliance_engine = ComplianceEngine()
        self.maturity_engine = MaturityEngine()
        self.recommendation_engine = RecommendationEngine()
        self.executive_summary_engine = ExecutiveSummaryEngine()

    def generate(self, scan_id: str, report_type: str, report_format: str, db: Session) -> ReportModel:
        scan = db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            raise ValueError(f"Scan {scan_id} not found")

        scan_results = db.query(ScanResult).filter(ScanResult.scan_id == scan_id).all() or []
        module_results = self._build_module_results(scan_results, db)
        all_findings = []
        for sr in scan_results:
            findings = db.query(ScanFinding).filter(ScanFinding.scan_result_id == sr.id).all() or []
            all_findings.extend(findings)

        confidence = self.confidence_engine.calculate(module_results) or {}
        confidence_pct = confidence.get("confidence_percentage")
        overall = self.scoring_engine.calculate_overall(module_results, confidence_pct=confidence_pct) or {}
        overall_score = overall.get("score")
        compliance = self.compliance_engine.map_findings(module_results) if overall_score is not None else {}
        recommendations = self.recommendation_engine.generate_recommendations(module_results, overall_score) if overall_score is not None else []
        top_risks = self.recommendation_engine.generate_top_risks(module_results) if overall_score is not None else []
        maturity = self.maturity_engine.calculate_maturity(
            score=overall_score,
            total_findings=overall.get("total_findings", len(all_findings)),
            failed_findings=sum(1 for f in all_findings if not (f.is_passed if f else False)),
            compliance_coverage=compliance.get("frameworks", {}),
            affected_layers=len(overall.get("affected_layers", set())),
            confidence_pct=confidence_pct,
            failed_modules=overall.get("failed_modules", 0),
            total_modules=overall.get("total_applicable_modules", 0),
        )
        executive = self.executive_summary_engine.generate(
            scan_id=scan.id,
            target_value=scan.target_value or "",
            target_type=scan.target_type or "",
            overall_score=overall_score,
            overall_grade=overall.get("grade", "N/A"),
            risk_level=overall.get("risk_level", "Unknown"),
            module_results=module_results,
            severity_counts=overall.get("findings_by_severity", {}),
            compliance=compliance,
            top_risks=top_risks,
            recommendations=recommendations,
            maturity=maturity,
            scan_date=scan.completed_at or scan.started_at,
        )

        data = self._prepare_report_data(scan, scan_results, all_findings, report_type, overall, compliance, recommendations, executive, maturity, confidence)

        storage_key = uuid.uuid4().hex[:8]
        storage_filename = f"report_{storage_key}"

        if report_format == "json":
            file_path = self._generate_json(data, storage_filename)
        elif report_format == "html":
            file_path = self._generate_html(data, storage_filename, report_type)
        elif report_format == "pdf":
            html_path = self._generate_html(data, storage_filename, report_type)
            file_path = self._generate_pdf(html_path, storage_filename)
        else:
            file_path = self._generate_html(data, storage_filename, report_type)

        download_name = build_download_filename(scan.target_value, report_type, datetime.utcnow())

        report = ReportModel(
            scan_id=scan_id,
            type=report_type,
            format=report_format,
            file_path=file_path,
            download_filename=download_name,
            created_by=str(scan.created_by),
        )
        db.add(report)
        db.commit()
        db.refresh(report)

        return report

    def _build_module_results(self, scan_results: List[ScanResult], db: Session) -> Dict[str, Any]:
        from app.scanners.base import ScanResult as SR, ScanFinding as SF
        results = {}
        for sr in scan_results:
            findings = db.query(ScanFinding).filter(ScanFinding.scan_result_id == sr.id).all()
            scan_findings = []
            for f in findings:
                scan_findings.append(SF(
                    id=f.finding_id or f.id,
                    title=f.title,
                    description=f.description or "",
                    severity=f.severity,
                    category=f.category or "",
                    remediation=f.remediation or "",
                    cvss_score=f.cvss_score,
                    cve_id=f.cve_id,
                    owasp_id=f.owasp_id,
                    compliance_mappings=f.compliance_mappings,
                    is_passed=bool(f.is_passed),
                    evidence=f.evidence,
                    impact=f.impact,
                    affected_asset=f.affected_asset,
                    references=f.references,
                ))
            raw = sr.raw_data or {}
            results[sr.module] = SR(
                module=sr.module,
                status=sr.status,
                score=sr.score,
                grade=sr.grade or "N/A",
                risk_level=sr.risk_level or "Unknown",
                findings=scan_findings,
                summary=sr.summary or "",
                raw_data=raw,
                failure_reason=raw.get("failure_reason"),
                error_type=raw.get("error_type"),
                error=raw.get("error_message"),
            )
        return results

    def _prepare_report_data(self, scan: Scan, results: list, findings: list,
                              report_type: str, overall: Dict[str, Any],
                              compliance: Dict[str, Any], recommendations: List[Dict[str, Any]],
                              executive: Dict[str, Any], maturity: Dict[str, Any],
                              confidence: Dict[str, Any]) -> Dict[str, Any]:
        total_score = overall.get("score") if overall else None
        data = {
            "report_type": report_type or "",
            "report_title": f"ESPAP Security Assessment - {(report_type or 'security').title()} Report",
            "report_date": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
            "generated_by": "ESPAP Enterprise Security Posture Assessment Platform",
            "version": "1.1.0",
            "executive_summary": executive or {},
            "overall_score": total_score,
            "overall_grade": overall.get("grade", "N/A") if overall else "N/A",
            "risk_level": overall.get("risk_level", "Unknown") if overall else "Unknown",
            "raw_score": overall.get("raw_score") if overall else None,
            "confidence_score": overall.get("confidence_score") if overall else None,
            "maturity": maturity or {},
            "confidence": confidence or {},
            "assessment_scope_limited": overall.get("assessment_scope_limited", False) if overall else False,
            "target": {
                "type": scan.target_type if scan else "",
                "value": scan.target_value if scan else "",
                "scan_date": scan.started_at.strftime("%Y-%m-%d %H:%M:%S") if scan and scan.started_at else "N/A",
                "scan_id": str(scan.id) if scan else "",
            },
            "module_results": [],
            "findings_summary": {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0, "total": 0},
            "findings": [],
            "compliance": compliance or {},
            "recommendations": (recommendations or [])[:10],
            "score_history": [],
        }

        for result in results or []:
            mod_findings = [f for f in (findings or []) if hasattr(f, 'scan_result_id') and f.scan_result_id == result.id]
            is_completed = result.status == MODULE_STATUS_COMPLETED
            module_data = {
                "module": result.module if result else "",
                "status": result.status if result else "",
                "score": result.score if result and is_completed else None,
                "grade": result.grade or "N/A" if result else "N/A",
                "risk_level": result.risk_level or "Unknown" if result else "Unknown",
                "summary": result.summary or "" if result else "",
                "findings_count": len(mod_findings) if is_completed else 0,
            }
            if result and result.status == "failed":
                raw = result.raw_data or {}
                module_data["failure_reason"] = raw.get("failure_reason") or getattr(result, "failure_reason", None) or "No diagnostic information available"
                module_data["error_type"] = raw.get("error_type") or getattr(result, "error_type", None) or ""
                module_data["error_message"] = raw.get("error_message") or getattr(result, "error", None) or ""
            data["module_results"].append(module_data)

        severity_map = {"CRITICAL": "critical", "HIGH": "high", "MEDIUM": "medium", "LOW": "low", "INFO": "info"}
        for finding in findings or []:
            sev = severity_map.get(finding.severity, "info")
            data["findings_summary"][sev] += 1
            data["findings_summary"]["total"] += 1

            finding_entry = {
                "id": finding.finding_id if finding else "",
                "title": finding.title if finding else "",
                "description": finding.description if finding else None,
                "severity": finding.severity if finding else "INFO",
                "category": finding.category if finding else None,
                "remediation": finding.remediation if finding else None,
                "cvss_score": finding.cvss_score if finding else None,
                "cve_id": finding.cve_id if finding else None,
                "owasp_id": finding.owasp_id if finding else None,
                "is_passed": finding.is_passed if finding else False,
                "compliance_mappings": finding.compliance_mappings or {} if finding else {},
                "evidence": finding.evidence if finding else None,
                "impact": finding.impact if finding else None,
                "affected_asset": finding.affected_asset if finding else None,
                "references": finding.references if finding else [],
            }
            if report_type == "executive":
                finding_entry.pop("description", None)
                finding_entry.pop("cvss_score", None)
            data["findings"].append(finding_entry)

        return data

    def _generate_json(self, data: Dict[str, Any], filename: str) -> str:
        file_path = os.path.join(self.reports_dir, f"{filename}.json")
        with open(file_path, "w") as f:
            json.dump(data, f, indent=2, default=str)
        logger.info(f"JSON report generated: {file_path}")
        return file_path

    def _generate_html(self, data: Dict[str, Any], filename: str, report_type: str) -> str:
        template = Template(REPORT_HTML_TEMPLATE)
        rendered = template.render(data=data)

        file_path = os.path.join(self.reports_dir, f"{filename}.html")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(rendered)
        logger.info(f"HTML report generated: {file_path}")
        return file_path

    def _generate_pdf(self, html_path: str, filename: str) -> str:
        from weasyprint import HTML
        pdf_path = os.path.join(self.reports_dir, f"{filename}.pdf")
        try:
            HTML(filename=html_path).write_pdf(pdf_path)
        except Exception as e:
            logger.error(f"PDF generation failed: {e}")
            if os.path.exists(pdf_path):
                os.remove(pdf_path)
            raise

        if not self._is_valid_pdf(pdf_path):
            logger.error(f"Generated PDF is corrupted or invalid: {pdf_path}")
            os.remove(pdf_path)
            raise RuntimeError("Generated PDF is corrupted or invalid")

        logger.info(f"PDF report generated: {pdf_path}")
        return pdf_path

    def _calculate_grade(self, score: float) -> str:
        return self.scoring_engine.calculate_grade(score)

    def _calculate_risk(self, score: float) -> str:
        return self.scoring_engine.calculate_risk_level(score)

    @staticmethod
    def _is_valid_pdf(file_path: str) -> bool:
        return is_valid_pdf(file_path)


def is_valid_pdf(file_path: str) -> bool:
    if not os.path.exists(file_path):
        return False
    if os.path.getsize(file_path) == 0:
        return False
    try:
        with open(file_path, "rb") as f:
            header = f.read(4)
        return header == b"%PDF"
    except OSError:
        return False
