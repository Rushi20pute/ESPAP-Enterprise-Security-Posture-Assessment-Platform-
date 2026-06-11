import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
import logging

logger = logging.getLogger(__name__)

MODULE_WEIGHTS = {
    "web": 0.25,
    "ssl": 0.20,
    "email": 0.20,
    "dns": 0.15,
    "cloud": 0.20,
}

MODULE_STATUS_COMPLETED = "completed"
MODULE_STATUS_FAILED = "failed"
MODULE_STATUS_SKIPPED = "skipped"
MODULE_STATUS_NOT_APPLICABLE = "not_applicable"

ASSESSMENT_COMPLETED = "Completed"
ASSESSMENT_PARTIAL = "Partial"
ASSESSMENT_FAILED = "Failed"
ASSESSMENT_NOT_APPLICABLE = "Not Applicable"

FAILURE_FINDINGS = {
    "web": {
        "Connection Refused": {
            "title": "Web Assessment Failed - Connection Refused",
            "description": "The web scanner could not connect to the target. The target may not be running an HTTP/S service, or a firewall is blocking the connection.",
            "severity": "INFO",
            "category": "Web Security",
            "remediation": "Verify the target is running a web server and is accessible on port 80/443.",
        },
        "Timeout": {
            "title": "Web Assessment Failed - Timeout",
            "description": "The web scanner timed out while attempting to connect to the target.",
            "severity": "INFO",
            "category": "Web Security",
            "remediation": "Check network connectivity and firewall rules. Consider increasing scan timeout.",
        },
        "No TLS Service Detected": {
            "title": "Web Assessment Failed - No HTTP Service Detected",
            "description": "The target does not appear to be running an HTTP web server on the standard ports.",
            "severity": "INFO",
            "category": "Web Security",
            "remediation": "Ensure a web server is running on the target and is accessible.",
        },
    },
    "ssl": {
        "Connection Refused": {
            "title": "SSL Assessment Failed - Connection Refused",
            "description": "The SSL scanner could not establish a TLS connection. The target may not support TLS, or a firewall is blocking port 443.",
            "severity": "INFO",
            "category": "SSL/TLS Security",
            "remediation": "Verify the target is running a TLS-enabled service.",
        },
        "Timeout": {
            "title": "SSL Assessment Failed - Timeout",
            "description": "The SSL scanner timed out while attempting a TLS handshake.",
            "severity": "INFO",
            "category": "SSL/TLS Security",
            "remediation": "Check network connectivity and consider increasing scan timeout.",
        },
        "No TLS Service Detected": {
            "title": "SSL Assessment Failed - No TLS Service Detected",
            "description": "The target does not appear to be running a TLS-enabled service on port 443.",
            "severity": "INFO",
            "category": "SSL/TLS Security",
            "remediation": "Ensure a TLS-enabled service is running on the target.",
        },
    },
    "email": {
        "No Email Service Detected": {
            "title": "Email Assessment Not Applicable",
            "description": "Email security assessment (SPF/DKIM/DMARC) is not applicable for this target type.",
            "severity": "INFO",
            "category": "Email Security",
            "remediation": "Email assessment is only available for domain targets.",
        },
    },
    "dns": {
        "No DNS Service Detected": {
            "title": "DNS Assessment Not Applicable",
            "description": "DNS security assessment is not applicable for this target type.",
            "severity": "INFO",
            "category": "DNS Security",
            "remediation": "DNS assessment is only available for domain targets.",
        },
    },
    "cloud": {
        "No Cloud Service Detected": {
            "title": "Cloud Assessment Not Applicable",
            "description": "Cloud security assessment is not applicable for this target type.",
            "severity": "INFO",
            "category": "Cloud Security",
            "remediation": "Cloud assessment requires a cloud provider target.",
        },
    },
}

DEFAULT_FAILURE = {
    "title": "Assessment Module Failed",
    "description": "The assessment module encountered an error and could not complete.",
    "severity": "INFO",
    "category": "General",
    "remediation": "Review the error details and retry the scan.",
}


# ---------------------------------------------------------------------------
# Error classification — maps raw exception text to a user-facing reason
# ---------------------------------------------------------------------------

ERROR_CLASSIFICATIONS = [
    (r"(?i)(connection.*refused|ConnectionRefusedError|ECONNREFUSED|all connection attempts failed|connection.*fail|no route to host)", "Connection Refused"),
    (r"(?i)(timed?.*out|timeout|TimeoutError|asyncio\.TimeoutError|no response)", "Connection Timed Out"),
    (r"(?i)(tls.*handshake|ssl.*handshake|SSLError|ssl_error|handshake.*fail|certificate.*verify|alert.*handshake)", "TLS Handshake Failed"),
    (r"(?i)(dns.*resol|NameResolutionError|Name or service not known|getaddrinfo|failed to resol|failed.*dns|host not found|nodename nor servname)", "DNS Resolution Failed"),
    (r"(?i)(no.*http|no.*service|http.*service|no.*web|does not appear.*http|no.*server)", "No HTTP Service Detected"),
    (r"(?i)(port.*closed|connection.*closed|ECONNRESET|connection.*reset|broken pipe)", "Port Closed"),
    (r"(?i)(host.*unreachable|network.*unreachable|no route)", "Host Unreachable"),
    (r"(?i)(invalid.*target|invalid.*domain|invalid.*host|invalid.*url|not a valid)", "Invalid Target"),
    (r"(?i)(scan timeout|exceeded)", "Connection Timed Out"),
]

ERROR_TITLES = {
    "Connection Refused": "Connection Refused — No service listening on the target port",
    "Connection Timed Out": "Connection Timed Out — Target did not respond within the scan window",
    "TLS Handshake Failed": "TLS Handshake Failed — Target does not support compatible TLS",
    "DNS Resolution Failed": "DNS Resolution Failed — The target domain could not be resolved",
    "No HTTP Service Detected": "No HTTP Service Detected — Target is not running an HTTP web server",
    "Port Closed": "Port Closed — The target port is not open or actively refused the connection",
    "Host Unreachable": "Host Unreachable — No network route to the target address",
    "Invalid Target": "Invalid Target — The provided target address is not valid",
}

ERROR_DESCRIPTIONS = {
    "Connection Refused": "The scanner attempted to connect to the target but the connection was actively refused. This typically means no service is listening on the specified port, or a firewall is explicitly rejecting the connection.",
    "Connection Timed Out": "The scanner sent connection requests to the target but received no response within the timeout period. This may indicate network issues, firewall filtering, or the target being offline.",
    "TLS Handshake Failed": "The scanner established a TCP connection but the TLS handshake failed. The target may not support TLS, or there is a protocol version/cipher mismatch.",
    "DNS Resolution Failed": "The scanner could not resolve the target domain name to an IP address. The domain may not exist, or DNS servers are unreachable.",
    "No HTTP Service Detected": "The scanner connected to the target but detected no HTTP service. The target may not be running a web server, or is using a non-standard port.",
    "Port Closed": "The TCP connection to the target port was closed or reset. This indicates the port is not accepting connections.",
    "Host Unreachable": "The scanner could not establish any network connection to the target address. The host may be offline, or a network partition exists between the scanner and the target.",
    "Invalid Target": "The target string is not a valid hostname, IP address, or URL. Cannot initiate a scan.",
}


def classify_error(error_text: Optional[str]) -> str:
    if not error_text:
        return "No Diagnostic Information Available"
    for pattern, reason in ERROR_CLASSIFICATIONS:
        if re.search(pattern, error_text):
            return reason
    first_word = error_text.split()[0] if error_text.split() else ""
    if first_word and len(first_word) > 2:
        return f"Assessment Error — {first_word}"
    return "Assessment Error"


def get_error_display(reason: str) -> Dict[str, str]:
    return {
        "reason": reason,
        "title": ERROR_TITLES.get(reason, reason),
        "description": ERROR_DESCRIPTIONS.get(
            reason,
            f"The assessment module encountered an issue. {reason}",
        ),
    }


def detect_target_type(value: str) -> str:
    ip_pattern = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")
    if ip_pattern.match(value.strip()):
        return "ip"
    if value.startswith(("http://", "https://")):
        return "url"
    if value in ("aws", "azure", "gcp"):
        return "cloud"
    return "domain"


def make_failure_finding(module: str, error: str, target: str) -> "ScanFinding":
    reason = classify_error(error)
    display = get_error_display(reason)

    return ScanFinding(
        id=f"{module}-fail-{uuid.uuid4().hex[:8]}",
        title=display["title"],
        description=display["description"],
        severity="INFO",
        category=f"{module.title()} Security",
        remediation=f"Verify the target is configured correctly and accessible. Raw error: {error[:200]}",
        is_passed=True,
        evidence={"error": error, "target": target, "failure_reason": reason},
        affected_asset=target,
        impact="Assessment could not be completed — no security evaluation available for this module.",
    )


def make_not_applicable_finding(module: str, target: str) -> "ScanFinding":
    info = FAILURE_FINDINGS.get(module, {}).get("No Service Detected",
        {"title": f"Assessment Not Applicable", "description": "", "severity": "INFO", "category": "", "remediation": ""})
    return ScanFinding(
        id=f"{module}-na-{uuid.uuid4().hex[:8]}",
        title=info["title"] or f"{module.title()} Assessment Not Applicable",
        description=info["description"] or f"{module.title()} assessment is not applicable for this target type.",
        severity="INFO",
        category=info["category"] or f"{module.title()} Security",
        remediation=info["remediation"] or "",
        is_passed=True,
        evidence={"reason": "not_applicable", "target": target},
        affected_asset=target,
    )


def classify_assessment_state(module_results: Dict[str, "ScanResult"]) -> str:
    total = len(module_results)
    if total == 0:
        return ASSESSMENT_NOT_APPLICABLE

    completed = sum(1 for r in module_results.values() if r.status == MODULE_STATUS_COMPLETED)
    failed = sum(1 for r in module_results.values() if r.status == MODULE_STATUS_FAILED)
    skipped = sum(1 for r in module_results.values() if r.status == MODULE_STATUS_SKIPPED)
    not_applicable = sum(1 for r in module_results.values() if r.status == MODULE_STATUS_NOT_APPLICABLE)

    actual = total - not_applicable
    if actual == 0:
        return ASSESSMENT_NOT_APPLICABLE
    if completed == 0 and failed > 0:
        return ASSESSMENT_FAILED
    if completed == actual:
        return ASSESSMENT_COMPLETED
    if completed > 0:
        return ASSESSMENT_PARTIAL
    return ASSESSMENT_FAILED


@dataclass
class ScanFinding:
    id: str
    title: str
    description: str
    severity: str
    category: str
    remediation: str
    cvss_score: Optional[float] = None
    cve_id: Optional[str] = None
    owasp_id: Optional[str] = None
    compliance_mappings: Optional[Dict[str, List[str]]] = None
    is_passed: bool = False
    evidence: Optional[Dict[str, Any]] = None
    impact: Optional[str] = None
    affected_asset: Optional[str] = None
    references: Optional[List[str]] = None


@dataclass
class ScanResult:
    module: str
    status: str
    score: Optional[float] = None
    grade: str = "N/A"
    risk_level: str = "Unknown"
    findings: List[ScanFinding] = field(default_factory=list)
    summary: str = ""
    raw_data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    failure_reason: Optional[str] = None
    error_type: Optional[str] = None


class BaseScanner(ABC):
    def __init__(self, target: str, options: Optional[Dict[str, Any]] = None):
        self.target = target
        self.options = options or {}
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None

    @abstractmethod
    async def scan(self) -> ScanResult:
        pass

    @abstractmethod
    def get_module_name(self) -> str:
        pass

    def calculate_grade(self, score: float) -> str:
        thresholds = [
            (95, "A+"), (90, "A"), (85, "A-"),
            (80, "B+"), (75, "B"), (70, "B-"),
            (65, "C+"), (60, "C"), (55, "C-"),
            (50, "D"),
        ]
        for threshold, grade in thresholds:
            if score >= threshold:
                return grade
        return "F"

    def calculate_risk_level(self, score: float) -> str:
        if score >= 85:
            return "Informational"
        elif score >= 70:
            return "Low Risk"
        elif score >= 50:
            return "Medium Risk"
        elif score >= 30:
            return "High Risk"
        else:
            return "Critical Risk"

    def generate_finding_id(self) -> str:
        return f"{self.get_module_name()}-{uuid.uuid4().hex[:8]}"
