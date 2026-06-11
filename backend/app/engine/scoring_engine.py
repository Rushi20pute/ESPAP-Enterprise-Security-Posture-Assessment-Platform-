import logging
from typing import Dict, List, Any, Optional
from app.scanners.base import (
    ScanResult, ScanFinding,
    MODULE_STATUS_COMPLETED, MODULE_STATUS_FAILED, MODULE_STATUS_NOT_APPLICABLE,
    ASSESSMENT_COMPLETED, ASSESSMENT_PARTIAL, ASSESSMENT_FAILED, ASSESSMENT_NOT_APPLICABLE,
    classify_assessment_state,
)

logger = logging.getLogger(__name__)

MODULE_WEIGHTS = {
    "web": 0.25,
    "ssl": 0.20,
    "email": 0.20,
    "dns": 0.15,
    "cloud": 0.20,
}

SEVERITY_PENALTIES = {
    "CRITICAL": 40,
    "HIGH": 25,
    "MEDIUM": 15,
    "LOW": 5,
    "INFO": 1,
}

GRADE_THRESHOLDS = [
    (95, "A+"), (90, "A"), (85, "A-"),
    (80, "B+"), (75, "B"), (70, "B-"),
    (65, "C+"), (60, "C"), (55, "C-"),
    (50, "D"),
]

GRADE_ORDER = ["A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F"]

GRADE_MIN_SCORES = {
    "A+": 95, "A": 90, "A-": 85,
    "B+": 80, "B": 75, "B-": 70,
    "C+": 65, "C": 60, "C-": 55,
    "D": 50, "F": 0,
}

MAX_LAYER_SCORE = 100.0

NA_SCORE = None
NA_GRADE = "N/A"
NA_RISK = "Unknown"


def _grade_index(grade: str) -> int:
    try:
        return GRADE_ORDER.index(grade)
    except ValueError:
        return len(GRADE_ORDER) - 1


def _grade_for_score(score: float) -> str:
    for threshold, grade in GRADE_THRESHOLDS:
        if score >= threshold:
            return grade
    return "F"


def _max_score_for_confidence(confidence_pct: float) -> Optional[float]:
    if confidence_pct < 25:
        return GRADE_MIN_SCORES["C"]
    if confidence_pct < 40:
        return GRADE_MIN_SCORES["B"]
    if confidence_pct < 60:
        return GRADE_MIN_SCORES["B+"]
    return None


def _score_penalty_for_failed_modules(failed_count: int, total_applicable: int) -> float:
    if total_applicable <= 0:
        return 0.0
    ratio = failed_count / total_applicable
    if ratio >= 0.75:
        return 40.0
    if ratio >= 0.50:
        return 25.0
    if ratio >= 0.25:
        return 10.0
    return 0.0


def _scope_penalty(completed_modules: int, total_module_count: int) -> float:
    if total_module_count <= 0:
        return 0.0
    ratio = completed_modules / total_module_count
    if ratio >= 0.8:
        return 0.0
    if ratio >= 0.6:
        return 5.0
    if ratio >= 0.4:
        return 10.0
    if ratio >= 0.2:
        return 15.0
    return 20.0


class ScoringEngine:
    def calculate_module_score(self, findings: List[ScanFinding]) -> float:
        if not findings:
            return MAX_LAYER_SCORE

        if all(f.is_passed for f in findings):
            return MAX_LAYER_SCORE

        total_penalty = 0.0
        for finding in findings:
            if not finding.is_passed:
                weight = SEVERITY_PENALTIES.get(finding.severity.upper(), 5)
                cvss_mod = 1.0
                if finding.cvss_score:
                    cvss_mod = min(finding.cvss_score / 10.0, 1.0)
                total_penalty += weight * cvss_mod

        score = max(0, MAX_LAYER_SCORE - total_penalty)
        return round(score, 2)

    def calculate_overall(
        self, module_results: Dict[str, ScanResult],
        confidence_pct: Optional[float] = None,
    ) -> Dict[str, Any]:
        module_scores: Dict[str, float] = {}
        severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
        affected_layers = set()
        total_findings = 0
        completed_modules = 0
        total_applicable = 0
        failed_modules = 0

        for module_name, result in module_results.items():
            if result.status == MODULE_STATUS_NOT_APPLICABLE:
                continue
            total_applicable += 1
            if result.status == MODULE_STATUS_FAILED:
                failed_modules += 1
            if result.status != MODULE_STATUS_COMPLETED:
                continue
            completed_modules += 1
            if result.score is not None:
                module_scores[module_name] = result.score
            for f in result.findings:
                total_findings += 1
                sev = f.severity.upper()
                if sev in severity_counts:
                    severity_counts[sev] += 1
                if not f.is_passed:
                    affected_layers.add(module_name)

        assessment_state = classify_assessment_state(module_results)
        scope_limited = total_applicable < len(MODULE_WEIGHTS)

        if not module_scores:
            return {
                "score": NA_SCORE,
                "grade": NA_GRADE,
                "risk_level": NA_RISK,
                "assessment_state": assessment_state,
                "total_findings": total_findings,
                "findings_by_severity": severity_counts,
                "module_scores": {},
                "affected_layers": set(),
                "completed_modules": 0,
                "failed_modules": failed_modules,
                "total_applicable_modules": total_applicable,
                "total_modules": len(module_results),
                "assessment_scope_limited": scope_limited,
                "raw_score": None,
                "confidence_score": None,
            }

        weighted_sum = 0.0
        total_weight = 0.0
        for module, score in module_scores.items():
            if score is None:
                continue
            weight = MODULE_WEIGHTS.get(module, 0.2)
            weighted_sum += score * weight
            total_weight += weight

        if total_weight <= 0:
            return {
                "score": NA_SCORE,
                "grade": NA_GRADE,
                "risk_level": NA_RISK,
                "assessment_state": assessment_state,
                "total_findings": total_findings,
                "findings_by_severity": severity_counts,
                "module_scores": {},
                "affected_layers": set(),
                "completed_modules": completed_modules,
                "failed_modules": failed_modules,
                "total_applicable_modules": total_applicable,
                "total_modules": len(module_results),
                "assessment_scope_limited": scope_limited,
                "raw_score": None,
                "confidence_score": None,
            }

        # --- Scoring Pipeline ---
        # 1. Raw Technical Score
        raw_score = round(weighted_sum / total_weight, 2)

        # 2. Confidence Adjustment
        adjusted_score = raw_score
        if confidence_pct is not None:
            max_score = _max_score_for_confidence(confidence_pct)
            if max_score is not None and adjusted_score > max_score:
                adjusted_score = max_score
        confidence_score = round(adjusted_score, 2)

        # 3. Failed Module Penalty
        failed_penalty = _score_penalty_for_failed_modules(failed_modules, total_applicable)
        adjusted_score = max(0, adjusted_score - failed_penalty)

        # 4. Scope Penalty
        scope_penalty = _scope_penalty(completed_modules, total_applicable)
        adjusted_score = max(0, adjusted_score - scope_penalty)

        final_score = round(adjusted_score, 2)
        grade = _grade_for_score(final_score)

        risk_level = self.calculate_risk_level(final_score, severity_counts, len(affected_layers))

        return {
            "score": final_score,
            "grade": grade,
            "risk_level": risk_level,
            "assessment_state": assessment_state,
            "total_findings": total_findings,
            "findings_by_severity": severity_counts,
            "module_scores": module_scores,
            "affected_layers": affected_layers,
            "completed_modules": completed_modules,
            "failed_modules": failed_modules,
            "total_applicable_modules": total_applicable,
            "total_modules": len(module_results),
            "assessment_scope_limited": scope_limited,
            "raw_score": raw_score,
            "confidence_score": confidence_score,
        }

    def calculate_grade(self, score: float) -> str:
        return _grade_for_score(score)

    def calculate_risk_level(
        self,
        score: float,
        severity_counts: Optional[Dict[str, int]] = None,
        affected_layers: Optional[int] = None,
    ) -> str:
        if score is None:
            return NA_RISK
        if severity_counts is None:
            severity_counts = {}
        if affected_layers is None:
            affected_layers = 0

        criticals = severity_counts.get("CRITICAL", 0)
        highs = severity_counts.get("HIGH", 0)

        if criticals >= 3 or (criticals >= 1 and affected_layers >= 3) or score < 30:
            return "Critical Risk"
        if criticals >= 1 or highs >= 3 or affected_layers >= 4 or score < 50:
            return "High Risk"
        if highs >= 1 or severity_counts.get("MEDIUM", 0) >= 3 or affected_layers >= 2 or score < 70:
            return "Medium Risk"
        if score < 85:
            return "Low Risk"
        return "Informational"


class ConfidenceEngine:
    def calculate(
        self,
        module_results: Dict[str, ScanResult],
    ) -> Dict[str, Any]:
        total_modules = len(module_results)
        if total_modules == 0:
            return {
                "confidence_percentage": 0.0,
                "confidence_level": "None",
                "completed_modules": 0,
                "total_modules": 0,
                "failed_modules": 0,
                "not_applicable_modules": 0,
                "explanation": "No modules were assessed.",
            }

        completed = sum(1 for r in module_results.values() if r.status == MODULE_STATUS_COMPLETED)
        failed = sum(1 for r in module_results.values() if r.status == MODULE_STATUS_FAILED)
        not_applicable = sum(1 for r in module_results.values() if r.status == MODULE_STATUS_NOT_APPLICABLE)
        applicable = total_modules - not_applicable

        if applicable == 0:
            return {
                "confidence_percentage": 0.0,
                "confidence_level": "None",
                "completed_modules": 0,
                "total_modules": total_modules,
                "failed_modules": 0,
                "not_applicable_modules": not_applicable,
                "explanation": "No applicable modules — all modules were marked as not applicable.",
            }

        total_checks = 0
        passed_checks = 0
        for r in module_results.values():
            if r.status == MODULE_STATUS_COMPLETED:
                total_checks += len(r.findings)
                passed_checks += sum(1 for f in r.findings if f.is_passed)

        module_completion_ratio = completed / max(applicable, 1)
        check_success_ratio = passed_checks / max(total_checks, 1) if total_checks > 0 else 1.0

        confidence = (module_completion_ratio * 0.7 + check_success_ratio * 0.3) * 100
        confidence = round(min(confidence, 100.0), 1)

        if confidence >= 90:
            level = "High Confidence"
        elif confidence >= 60:
            level = "Medium Confidence"
        elif confidence >= 30:
            level = "Low Confidence"
        else:
            level = "Very Low Confidence"

        explanation_parts = []
        explanation_parts.append(f"{completed}/{applicable} applicable modules completed")
        if failed > 0:
            explanation_parts.append(f"{failed} modules failed")
        if not_applicable > 0:
            explanation_parts.append(f"{not_applicable} modules not applicable")
        if total_checks > 0:
            explanation_parts.append(f"{passed_checks}/{total_checks} checks passed")
        explanation = "; ".join(explanation_parts) + "."

        return {
            "confidence_percentage": confidence,
            "confidence_level": level,
            "completed_modules": completed,
            "total_modules": total_modules,
            "applicable_modules": applicable,
            "failed_modules": failed,
            "not_applicable_modules": not_applicable,
            "total_checks": total_checks,
            "passed_checks": passed_checks,
            "explanation": explanation,
        }
