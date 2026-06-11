import logging
from typing import Dict, List, Any
from app.scanners.base import ScanResult, ScanFinding
from app.data.compliance_mappings import SEVERITY_PRIORITY

logger = logging.getLogger(__name__)

RECOMMENDATION_DETAILS = {
    "Missing Content-Security-Policy": {
        "priority": 1,
        "category": "Web Security",
        "risk_reduction": "High - Prevents XSS and data injection attacks",
    },
    "Missing Strict-Transport-Security": {
        "priority": 2,
        "category": "Web Security",
        "risk_reduction": "High - Enforces HTTPS connections",
    },
    "HTTP Downgrade Possible": {
        "priority": 3,
        "category": "Web Security",
        "risk_reduction": "High - Prevents protocol downgrade attacks",
    },
    "HTTPS Not Enforced": {
        "priority": 3,
        "category": "Web Security",
        "risk_reduction": "Critical - Enables man-in-the-middle attacks",
    },
    "Missing DMARC Record": {
        "priority": 4,
        "category": "Email Security",
        "risk_reduction": "High - Prevents email spoofing and phishing",
    },
    "Weak DMARC Policy": {
        "priority": 4,
        "category": "Email Security",
        "risk_reduction": "Medium - Reduces email spoofing effectiveness",
    },
    "Missing SPF Record": {
        "priority": 5,
        "category": "Email Security",
        "risk_reduction": "High - Prevents email spoofing",
    },
    "Missing DKIM Record": {
        "priority": 5,
        "category": "Email Security",
        "risk_reduction": "Medium - Ensures email integrity",
    },
    "No MX Redundancy": {
        "priority": 6,
        "category": "Email Security",
        "risk_reduction": "Medium - Ensures email availability",
    },
    "Missing X-Frame-Options": {
        "priority": 7,
        "category": "Web Security",
        "risk_reduction": "Medium - Prevents clickjacking attacks",
    },
    "Missing X-Content-Type-Options": {
        "priority": 8,
        "category": "Web Security",
        "risk_reduction": "Medium - Prevents MIME-type sniffing",
    },
    "TLS 1.0 Enabled": {
        "priority": 2,
        "category": "SSL/TLS Security",
        "risk_reduction": "High - Eliminates weak protocol support",
    },
    "TLS 1.1 Enabled": {
        "priority": 3,
        "category": "SSL/TLS Security",
        "risk_reduction": "High - Eliminates weak protocol support",
    },
    "Weak Cipher Suite": {
        "priority": 2,
        "category": "SSL/TLS Security",
        "risk_reduction": "High - Prevents cryptographic attacks",
    },
    "Expired Certificate": {
        "priority": 1,
        "category": "SSL/TLS Security",
        "risk_reduction": "Critical - Ensures trusted communications",
    },
    "DNSSEC Not Enabled": {
        "priority": 5,
        "category": "DNS Security",
        "risk_reduction": "Medium - Prevents DNS spoofing",
    },
    "Zone Transfer Vulnerable": {
        "priority": 4,
        "category": "DNS Security",
        "risk_reduction": "High - Prevents DNS information disclosure",
    },
    "Public Bucket Exposure": {
        "priority": 1,
        "category": "Cloud Security",
        "risk_reduction": "Critical - Prevents data leaks",
    },
    "Overly Permissive IAM Policy": {
        "priority": 2,
        "category": "Cloud Security",
        "risk_reduction": "High - Enforces least privilege",
    },
    "Open Security Group": {
        "priority": 3,
        "category": "Cloud Security",
        "risk_reduction": "High - Reduces attack surface",
    },
    "Public Storage Container": {
        "priority": 1,
        "category": "Cloud Security",
        "risk_reduction": "Critical - Prevents data leaks",
    },
}


class RecommendationEngine:
    def generate_recommendations(
        self,
        module_results: Dict[str, ScanResult],
        overall_score: float,
    ) -> List[Dict[str, Any]]:
        failed = []
        for module_name, result in module_results.items():
            if result.status != "completed":
                continue
            for finding in result.findings:
                if not finding.is_passed:
                    failed.append((module_name, finding))

        scored = []
        for module_name, finding in failed:
            base = RECOMMENDATION_DETAILS.get(finding.title, {})
            sev_score = SEVERITY_PRIORITY.get(finding.severity.upper(), 1)
            priority = base.get("priority", 10)
            score = (6 - sev_score) * 2 + (10 - priority)
            scored.append((score, module_name, finding, base))

        scored.sort(key=lambda x: x[0], reverse=True)

        recommendations = []
        for i, (_, module_name, finding, base) in enumerate(scored, 1):
            recommendations.append({
                "priority_rank": i,
                "title": finding.title,
                "severity": finding.severity,
                "module": module_name,
                "category": base.get("category", finding.category or "General"),
                "risk_reduction": base.get("risk_reduction", "Medium"),
                "remediation": finding.remediation,
                "affected_asset": finding.affected_asset or "",
            })

        return recommendations

    def generate_top_risks(self, module_results: Dict[str, ScanResult]) -> List[str]:
        risks = []
        for module_name, result in module_results.items():
            if result.status != "completed":
                continue
            for finding in result.findings:
                if not finding.is_passed and finding.severity.upper() in ("CRITICAL", "HIGH"):
                    risks.append(finding.title)
        seen = []
        for r in risks:
            if r not in seen:
                seen.append(r)
        return seen[:10]
