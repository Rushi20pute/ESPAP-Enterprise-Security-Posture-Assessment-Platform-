import logging
from typing import Dict, Any, Optional
from app.data.compliance_mappings import MATURITY_LEVELS

logger = logging.getLogger(__name__)


class MaturityEngine:
    MATURITY_ORDER = ["Initial", "Developing", "Defined", "Managed", "Optimized"]

    def calculate_maturity(
        self,
        score: Optional[float],
        total_findings: int,
        failed_findings: int,
        compliance_coverage: Dict[str, Any],
        affected_layers: int,
        confidence_pct: Optional[float] = None,
        failed_modules: int = 0,
        total_modules: int = 0,
    ) -> Dict[str, Any]:
        if score is None:
            return {
                "level": 0,
                "name": "Not Assessed",
                "score": None,
                "progress_to_next": 0.0,
                "next_level": "Initial",
                "description": "No assessment data available — one or more modules did not complete.",
            }

        avg_coverage = 0.0
        if compliance_coverage:
            coverages = []
            for c in compliance_coverage.values():
                if isinstance(c, dict):
                    pct = c.get("coverage_pct") or c.get("coverage_percentage")
                elif isinstance(c, (int, float)):
                    pct = float(c)
                else:
                    continue
                if pct is not None:
                    coverages.append(float(pct))
            avg_coverage = sum(coverages) / len(coverages) if coverages else 0

        finding_ratio = failed_findings / max(total_findings, 1)
        layer_ratio = affected_layers / 5.0

        # Failed module penalty: each failed module reduces maturity
        module_penalty = 0.0
        if total_modules > 0:
            module_penalty = (failed_modules / total_modules) * 20.0

        raw_score = (
            score * 0.40 +
            (100 - (finding_ratio * 100)) * 0.25 +
            avg_coverage * 0.20 +
            (100 - (layer_ratio * 100)) * 0.15 -
            module_penalty
        )
        raw_score = max(0, min(100, raw_score))

        result = self._get_level(raw_score)

        if confidence_pct is not None:
            result = self._cap_by_confidence(result, confidence_pct)

        return result

    def _cap_by_confidence(
        self, result: Dict[str, Any], confidence_pct: float
    ) -> Dict[str, Any]:
        max_level = None
        if confidence_pct < 30:
            max_level = "Initial"
        elif confidence_pct < 50:
            max_level = "Developing"
        elif confidence_pct < 70:
            max_level = "Defined"

        if max_level is None:
            return result

        current_name = result["name"]
        if current_name not in self.MATURITY_ORDER:
            return result
        max_idx = self.MATURITY_ORDER.index(max_level)
        current_idx = self.MATURITY_ORDER.index(current_name)

        if current_idx > max_idx:
            result["level"] = max_idx
            result["name"] = max_level
            result["score"] = None
            result["progress_to_next"] = 0.0
            result["next_level"] = (
                self.MATURITY_ORDER[max_idx + 1]
                if max_idx + 1 < len(self.MATURITY_ORDER)
                else None
            )
            result["description"] = (
                f"Maturity capped at {max_level} due to low assessment confidence ({confidence_pct}%). "
                "Complete more scans for a higher maturity rating."
            )

        return result

    def _get_level(self, score: float) -> Dict[str, Any]:
        level = MATURITY_LEVELS[0]
        for lvl in reversed(MATURITY_LEVELS):
            if score >= lvl["min_score"]:
                level = lvl
                break

        next_level = None
        for lvl in MATURITY_LEVELS:
            if lvl["level"] == level["level"] + 1:
                next_level = lvl
                break

        score_in_level = score - level["min_score"]
        if next_level:
            range_size = next_level["min_score"] - level["min_score"]
            progress = round((score_in_level / range_size) * 100, 1) if range_size > 0 else 100
        else:
            progress = 100.0

        return {
            "level": level["level"],
            "name": level["name"],
            "score": round(score, 2),
            "progress_to_next": min(progress, 100.0),
            "next_level": next_level["name"] if next_level else None,
            "description": level["description"],
        }
