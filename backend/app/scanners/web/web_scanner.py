import asyncio
import logging
import re
from typing import Dict, List, Any, Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.scanners.base import BaseScanner, ScanResult, ScanFinding, classify_error

logger = logging.getLogger(__name__)

SECURITY_HEADERS = {
    "Content-Security-Policy": {
        "severity": "HIGH",
        "description": "Content Security Policy (CSP) helps prevent XSS and data injection attacks",
        "remediation": "Implement a Content-Security-Policy header with appropriate directives",
        "impact": "Increases exposure to Cross-Site Scripting (XSS) and data injection attacks",
        "references": ["OWASP Secure Headers Project", "MDN CSP Documentation"],
    },
    "Strict-Transport-Security": {
        "severity": "HIGH",
        "description": "HTTP Strict Transport Security (HSTS) enforces HTTPS connections",
        "remediation": "Implement Strict-Transport-Security header with max-age >= 31536000",
        "impact": "Enables man-in-the-middle attacks via protocol downgrade",
        "references": ["OWASP Secure Headers Project", "HSTS RFC 6797"],
    },
    "X-Frame-Options": {
        "severity": "MEDIUM",
        "description": "X-Frame-Options prevents clickjacking attacks by controlling frame embedding",
        "remediation": "Add X-Frame-Options: DENY or SAMEORIGIN header",
        "impact": "Increases risk of clickjacking and UI redressing attacks",
        "references": ["OWASP Clickjacking Defense", "MDN X-Frame-Options"],
    },
    "X-Content-Type-Options": {
        "severity": "MEDIUM",
        "description": "X-Content-Type-Options prevents MIME type sniffing",
        "remediation": "Add X-Content-Type-Options: nosniff header",
        "impact": "Allows MIME-type sniffing attacks that can lead to XSS",
        "references": ["OWASP Secure Headers Project"],
    },
    "Referrer-Policy": {
        "severity": "LOW",
        "description": "Referrer-Policy controls how much referrer information is sent",
        "remediation": "Add Referrer-Policy: strict-origin-when-cross-origin header",
        "impact": "Exposes referrer information in cross-origin requests",
        "references": ["OWASP Secure Headers Project", "Referrer Policy Spec"],
    },
    "Permissions-Policy": {
        "severity": "LOW",
        "description": "Permissions-Policy controls browser feature access",
        "remediation": "Implement Permissions-Policy header restricting unnecessary features",
        "impact": "Unrestricted browser feature access by embedded content",
        "references": ["Permissions Policy Specification", "OWASP Secure Headers"],
    },
}


class WebSecurityScanner(BaseScanner):
    def __init__(self, target: str, options: Optional[Dict[str, Any]] = None):
        super().__init__(target, options)
        self.target_url = self._normalize_url(target)

    def get_module_name(self) -> str:
        return "web"

    def _normalize_url(self, target: str) -> str:
        if not target.startswith(("http://", "https://")):
            return f"https://{target}"
        return target

    async def scan(self) -> ScanResult:
        findings = []
        raw_data = {}

        try:
            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=10.0,
                verify=False,
            ) as client:
                response = await client.get(self.target_url)
                raw_data["status_code"] = response.status_code
                raw_data["headers"] = dict(response.headers)
                raw_data["url"] = str(response.url)

                header_findings = self._check_security_headers(response.headers)
                findings.extend(header_findings)

                cookie_findings = self._check_cookie_security(response.headers)
                findings.extend(cookie_findings)

                if response.status_code == 200 and "text/html" in response.headers.get("content-type", ""):
                    content = response.text
                    raw_data["content_length"] = len(content)
                    exposure_findings = self._check_web_exposure(content, str(response.url))
                    findings.extend(exposure_findings)

                https_findings = await self._check_https_enforcement(client, self.target_url)
                findings.extend(https_findings)

            score = self._calculate_score(findings)
            grade = self.calculate_grade(score)
            risk_level = self.calculate_risk_level(score)

            return ScanResult(
                module="web",
                status="completed",
                score=score,
                grade=grade,
                risk_level=risk_level,
                findings=findings,
                summary=f"Web security scan completed for {self.target}. Found {len(findings)} issues.",
                raw_data=raw_data,
            )
        except httpx.ConnectError as e:
            return ScanResult(
                module="web",
                status="failed",
                error=f"Connection error: {str(e)}",
            )
        except Exception as e:
            logger.error(f"Web scan error for {self.target}: {e}")
            reason = classify_error(str(e))
            return ScanResult(
                module="web",
                status="failed",
                error=str(e),
                failure_reason=reason,
                error_type=reason,
            )

    def _check_security_headers(self, headers: dict) -> List[ScanFinding]:
        findings = []
        for header, info in SECURITY_HEADERS.items():
            value = headers.get(header.lower())
            if not value:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Missing {header}",
                    description=info["description"],
                    severity=info["severity"],
                    category="HTTP Security Headers",
                    remediation=info["remediation"],
                    is_passed=False,
                    evidence={"header_name": header, "response_headers": list(headers.keys())},
                    impact=info.get("impact", "Increases attack surface for web-based attacks"),
                    affected_asset=self.target_url,
                    references=info.get("references", []),
                ))
            else:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"{header} Present",
                    description=f"{header} header is properly configured: {value[:100]}",
                    severity="INFO",
                    category="HTTP Security Headers",
                    remediation="No remediation needed",
                    is_passed=True,
                    evidence={"header_name": header, "header_value": value[:100]},
                    affected_asset=self.target_url,
                ))
        return findings

    def _check_cookie_security(self, headers: dict) -> List[ScanFinding]:
        findings = []
        cookies = headers.get("set-cookie", "")
        if not cookies:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="No Cookies Set",
                description="No cookies were set by the application",
                severity="INFO",
                category="Cookie Security",
                remediation="Ensure cookies are properly configured when implemented",
                is_passed=True,
                evidence={"set_cookie_header": "not present"},
                affected_asset=self.target_url,
            ))
            return findings

        cookie_list = cookies.split(", ") if ", " in cookies else [cookies]
        for cookie in cookie_list:
            cookie_name = cookie.split("=")[0] if "=" in cookie else "unknown"
            flags_present = []

            if "Secure" not in cookie:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Cookie Missing Secure Flag: {cookie_name}",
                    description=f"Cookie '{cookie_name}' is missing the Secure flag, allowing transmission over unencrypted HTTP",
                    severity="HIGH",
                    category="Cookie Security",
                    remediation="Add the Secure flag to all cookies to ensure they are only sent over HTTPS",
                    is_passed=False,
                    evidence={"cookie_name": cookie_name, "cookie_value": cookie, "missing_flag": "Secure"},
                    impact="Cookie transmitted over unencrypted HTTP, enabling session hijacking via network sniffing",
                    affected_asset=self.target_url,
                    references=["OWASP Session Management", "RFC 6265"],
                ))
            else:
                flags_present.append("Secure")

            if "HttpOnly" not in cookie:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Cookie Missing HttpOnly Flag: {cookie_name}",
                    description=f"Cookie '{cookie_name}' is missing the HttpOnly flag, allowing JavaScript access",
                    severity="MEDIUM",
                    category="Cookie Security",
                    remediation="Add the HttpOnly flag to cookies not requiring JavaScript access",
                    is_passed=False,
                    evidence={"cookie_name": cookie_name, "cookie_value": cookie, "missing_flag": "HttpOnly"},
                    impact="Cookie accessible via JavaScript, increasing risk of XSS-based session theft",
                    affected_asset=self.target_url,
                    references=["OWASP Session Management", "OWASP XSS Prevention"],
                ))
            else:
                flags_present.append("HttpOnly")

            if "SameSite" not in cookie:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Cookie Missing SameSite Flag: {cookie_name}",
                    description=f"Cookie '{cookie_name}' is missing the SameSite attribute",
                    severity="LOW",
                    category="Cookie Security",
                    remediation="Add SameSite=Lax or SameSite=Strict to cookies for CSRF protection",
                    is_passed=False,
                    evidence={"cookie_name": cookie_name, "cookie_value": cookie, "missing_flag": "SameSite"},
                    impact="Increased susceptibility to Cross-Site Request Forgery (CSRF) attacks",
                    affected_asset=self.target_url,
                    references=["OWASP CSRF Prevention", "SameSite RFC"],
                ))
            else:
                flags_present.append("SameSite")

            if len(flags_present) >= 3:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Cookie Securely Configured: {cookie_name}",
                    description=f"Cookie '{cookie_name}' has Secure, HttpOnly, and SameSite flags",
                    severity="INFO",
                    category="Cookie Security",
                    remediation="No remediation needed",
                    is_passed=True,
                    evidence={"cookie_name": cookie_name, "flags_present": flags_present},
                    affected_asset=self.target_url,
                ))

        return findings

    def _check_web_exposure(self, content: str, url: str) -> List[ScanFinding]:
        findings = []

        exposure_patterns = {
            "Directory Listing": [
                r"Index of /",
                r"<title>Index of</title>",
                r"Parent Directory</a>",
            ],
            "Admin Panel": [
                r"/admin/",
                r"/administrator/",
                r"/wp-admin/",
                r"/login/",
                r"/cpanel/",
                r"/phpmyadmin/",
            ],
            "Default Page": [
                r"Welcome to nginx",
                r"Apache2 Ubuntu Default Page",
                r"Welcome to IIS",
                r"It works!",
            ],
            "Sensitive Endpoint": [
                r"/\.env",
                r"/\.git/config",
                r"/wp-config\.php",
                r"/config\.php",
                r"/server-status",
                r"/phpinfo\.php",
            ],
        }

        exposure_impacts = {
            "Directory Listing": "Exposes directory structure and files, aiding attacker reconnaissance",
            "Admin Panel": "Exposes administrative interfaces to potential attackers",
            "Default Page": "Reveals server software and version information",
            "Sensitive Endpoint": "Exposes sensitive configuration files containing credentials or secrets",
        }

        for category, patterns in exposure_patterns.items():
            for pattern in patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    findings.append(ScanFinding(
                        id=self.generate_finding_id(),
                        title=f"Exposed {category} Detected",
                        description=f"Pattern '{pattern}' was found in the response content, indicating potential {category.lower()} exposure",
                        severity="HIGH" if category in ["Directory Listing", "Sensitive Endpoint"] else "MEDIUM",
                        category="Web Exposure",
                        remediation=f"Remove or restrict access to the identified {category.lower()} resource",
                        is_passed=False,
                        evidence={"pattern": pattern, "url": url, "content_excerpt": content[:500]},
                        impact=exposure_impacts.get(category, "Increases attack surface"),
                        affected_asset=url,
                        references=["OWASP Information Disclosure", "CWE-200"],
                    ))

        return findings

    async def _check_https_enforcement(self, client: httpx.AsyncClient, url: str) -> List[ScanFinding]:
        findings = []

        if url.startswith("https://"):
            http_url = url.replace("https://", "http://")
            try:
                http_response = await client.get(http_url, follow_redirects=True)
                if str(http_response.url).startswith("http://"):
                    findings.append(ScanFinding(
                        id=self.generate_finding_id(),
                        title="HTTP Downgrade Possible",
                        description="Server responds on HTTP without redirecting to HTTPS, allowing downgrade attacks",
                        severity="HIGH",
                        category="HTTPS Enforcement",
                        remediation="Configure server to redirect all HTTP traffic to HTTPS with a 301 redirect",
                        is_passed=False,
                        evidence={"http_url": http_url, "final_url": str(http_response.url), "status_code": http_response.status_code},
                        impact="Attackers can intercept HTTP traffic and perform man-in-the-middle attacks",
                        affected_asset=url,
                        references=["OWASP Transport Layer Protection", "CWE-319"],
                    ))
                else:
                    findings.append(ScanFinding(
                        id=self.generate_finding_id(),
                        title="HTTPS Redirect Enforced",
                        description="HTTP requests are properly redirected to HTTPS",
                        severity="INFO",
                        category="HTTPS Enforcement",
                        remediation="No remediation needed",
                        is_passed=True,
                        evidence={"http_url": http_url, "final_url": str(http_response.url)},
                        affected_asset=url,
                    ))
            except Exception:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="HTTPS Redirect Check Inconclusive",
                    description="Could not verify HTTP to HTTPS redirect",
                    severity="LOW",
                    category="HTTPS Enforcement",
                    remediation="Manually verify HTTP to HTTPS redirect configuration",
                    is_passed=True,
                    evidence={"http_url": http_url, "error": "Connection failed"},
                    affected_asset=url,
                ))
        else:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="HTTPS Not Enforced",
                description="Site is accessible over plain HTTP without HTTPS",
                severity="CRITICAL",
                category="HTTPS Enforcement",
                remediation="Enable HTTPS and redirect all HTTP traffic to HTTPS",
                is_passed=False,
                evidence={"url": url, "scheme": "http"},
                impact="All data transmitted over unencrypted HTTP is visible to attackers",
                affected_asset=url,
                references=["OWASP Transport Layer Protection", "CWE-319", "PCI DSS 4.1"],
            ))

        return findings

    def _calculate_score(self, findings: List[ScanFinding]) -> float:
        severity_weights = {"CRITICAL": 40, "HIGH": 25, "MEDIUM": 15, "LOW": 5, "INFO": 0}
        penalty = 0.0
        for f in findings:
            if not f.is_passed:
                penalty += severity_weights.get(f.severity.upper(), 5)
        score = max(0, 100 - penalty)
        return round(score, 2)
