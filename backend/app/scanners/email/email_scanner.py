import asyncio
import logging
import re
from typing import Dict, List, Any, Optional
import dns.resolver
import dns.exception
import dns.zone

from app.scanners.base import BaseScanner, ScanResult, ScanFinding, classify_error

logger = logging.getLogger(__name__)


class EmailSecurityScanner(BaseScanner):
    def __init__(self, target: str, options: Optional[Dict[str, Any]] = None):
        super().__init__(target, options)
        self.domain = target

    def get_module_name(self) -> str:
        return "email"

    async def scan(self) -> ScanResult:
        findings = []
        raw_data = {}

        try:
            spf_result = await self._check_spf()
            raw_data["spf"] = spf_result
            findings.extend(self._create_spf_findings(spf_result))

            dkim_result = await self._check_dkim()
            raw_data["dkim"] = dkim_result
            findings.extend(self._create_dkim_findings(dkim_result))

            dmarc_result = await self._check_dmarc()
            raw_data["dmarc"] = dmarc_result
            findings.extend(self._create_dmarc_findings(dmarc_result))

            mx_result = await self._check_mx()
            raw_data["mx"] = mx_result
            findings.extend(self._create_mx_findings(mx_result))

            score = self._calculate_score(findings)
            grade = self.calculate_grade(score)
            risk_level = self.calculate_risk_level(score)

            return ScanResult(
                module="email",
                status="completed",
                score=score,
                grade=grade,
                risk_level=risk_level,
                findings=findings,
                summary=f"Email security scan completed for {self.domain}. Found {len(findings)} issues.",
                raw_data=raw_data,
            )
        except Exception as e:
            logger.error(f"Email scan error for {self.domain}: {e}")
            reason = classify_error(str(e))
            return ScanResult(
                module="email",
                status="failed",
                error=str(e),
                failure_reason=reason,
                error_type=reason,
            )

    async def _check_spf(self) -> Dict[str, Any]:
        result = {"exists": False, "record": None, "is_valid": False, "policy": None, "issues": []}
        try:
            resolver = dns.resolver.Resolver()
            resolver.timeout = 3
            resolver.lifetime = 3

            answers = resolver.resolve(self.domain, "TXT")
            for rdata in answers:
                txt = str(rdata).strip('"')
                if txt.startswith("v=spf1"):
                    result["exists"] = True
                    result["record"] = txt
                    result["is_valid"] = True

                    if "+all" in txt or "?all" in txt:
                        result["policy"] = "permissive"
                        result["issues"].append("SPF policy is permissive (+all or ?all)")
                    elif "~all" in txt:
                        result["policy"] = "softfail"
                        result["issues"].append("SPF policy is softfail (~all)")
                    elif "-all" in txt:
                        result["policy"] = "hardfail"
                    else:
                        result["policy"] = "none"
                        result["issues"].append("SPF record missing explicit all mechanism")

                    ip4_count = txt.count("ip4:")
                    if ip4_count > 10:
                        result["issues"].append(f"SPF record has {ip4_count} ip4 lookups, may exceed DNS lookup limits")

                    redirect = txt.count("redirect=")
                    if redirect > 0 and result["policy"] == "none":
                        result["issues"].append("SPF uses redirect without explicit all mechanism")

                    dns_lookups = txt.count("include:") + txt.count("a:") + txt.count("mx:") + txt.count("ptr:") + ip4_count
                    if dns_lookups > 10:
                        result["issues"].append(f"SPF record requires {dns_lookups} DNS lookups, exceeding the 10-lookup limit")
                    break
        except dns.resolver.NoAnswer:
            result["issues"].append("No TXT records found for SPF")
        except dns.resolver.NXDOMAIN:
            result["issues"].append("Domain does not exist")
        except Exception as e:
            result["issues"].append(f"DNS resolution error: {str(e)}")

        return result

    def _create_spf_findings(self, spf_result: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        if not spf_result["exists"]:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="Missing SPF Record",
                description="No SPF (Sender Policy Framework) record found. This allows email spoofing and makes your domain more susceptible to phishing attacks.",
                severity="HIGH",
                category="SPF",
                remediation="Create an SPF record: v=spf1 include:_spf.google.com ~all (adjust for your mail servers). Use -all for strict enforcement.",
                cvss_score=7.5,
                is_passed=False,
            ))
        else:
            policy = spf_result.get("policy", "none")
            if policy in ("permissive", "softfail"):
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Weak SPF Policy: {policy.upper()}",
                    description=f"SPF record exists but uses weak policy ({policy}). This still allows some spoofed emails.",
                    severity="MEDIUM",
                    category="SPF",
                    remediation="Change SPF policy from ~all (softfail) to -all (hardfail) to strictly enforce SPF",
                    cvss_score=5.5,
                    is_passed=False,
                    evidence={"spf_record": spf_result["record"]},
                ))
            else:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="SPF Record Properly Configured",
                    description="SPF record exists with hardfail policy (-all)",
                    severity="INFO",
                    category="SPF",
                    remediation="No remediation needed.",
                    is_passed=True,
                ))

        return findings

    async def _check_dkim(self) -> Dict[str, Any]:
        result = {"exists": False, "selectors_tested": [], "records": [], "is_valid": False, "issues": []}
        selectors = ["default", "google", "selector1", "selector2", "dkim", "mail", "mandrill", "sparkpost", "sendgrid", "mx"]

        def _check_selector(selector: str) -> dict:
            res = dns.resolver.Resolver()
            res.timeout = 3
            res.lifetime = 3
            try:
                dkim_domain = f"{selector}._domainkey.{self.domain}"
                answers = res.resolve(dkim_domain, "TXT")
                for rdata in answers:
                    txt = str(rdata).strip('"')
                    if "v=DKIM1" in txt:
                        return {"selector": selector, "record": txt, "found": True}
            except Exception:
                pass
            return {"selector": selector, "found": False}

        try:
            loop = asyncio.get_event_loop()
            results = await asyncio.gather(*[
                loop.run_in_executor(None, _check_selector, s) for s in selectors
            ])

            for r in results:
                result["selectors_tested"].append(r["selector"])
                if r["found"]:
                    result["exists"] = True
                    result["is_valid"] = True
                    result["records"].append({"selector": r["selector"], "record": r["record"]})
        except Exception as e:
            result["issues"].append(f"DKIM resolution error: {str(e)}")

        return result

    def _create_dkim_findings(self, dkim_result: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        if not dkim_result["exists"]:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="Missing DKIM Record",
                description="No DKIM (DomainKeys Identified Mail) record found. Emails from your domain cannot be cryptographically signed, reducing trust and deliverability.",
                severity="HIGH",
                category="DKIM",
                remediation="Generate DKIM keys and publish a DKIM record for your domain. Configure your email server to sign outgoing emails with DKIM.",
                cvss_score=7.0,
                is_passed=False,
            ))
        else:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="DKIM Record Found",
                description=f"DKIM is configured with {len(dkim_result['records'])} selector(s): {', '.join(r['selector'] for r in dkim_result['records'])}",
                severity="INFO",
                category="DKIM",
                remediation="No remediation needed. Ensure DKIM keys are rotated periodically.",
                is_passed=True,
            ))

        return findings

    async def _check_dmarc(self) -> Dict[str, Any]:
        result = {"exists": False, "record": None, "policy": None, "pct": None, "rua": None, "ruf": None, "is_valid": False, "issues": []}
        try:
            resolver = dns.resolver.Resolver()
            resolver.timeout = 3
            resolver.lifetime = 3

            dmarc_domain = f"_dmarc.{self.domain}"
            answers = resolver.resolve(dmarc_domain, "TXT")
            for rdata in answers:
                txt = str(rdata).strip('"')
                if txt.startswith("v=DMARC1"):
                    result["exists"] = True
                    result["record"] = txt
                    result["is_valid"] = True

                    policy_match = re.search(r'p=(\w+)', txt)
                    if policy_match:
                        result["policy"] = policy_match.group(1)
                        if policy_match.group(1) == "none":
                            result["issues"].append("DMARC policy is 'none' - no enforcement")
                    else:
                        result["issues"].append("DMARC record missing policy (p=)")

                    pct_match = re.search(r'pct=(\d+)', txt)
                    result["pct"] = int(pct_match.group(1)) if pct_match else 100

                    rua_match = re.search(r'rua=([^\s;]+)', txt)
                    result["rua"] = rua_match.group(1) if rua_match else None

                    ruf_match = re.search(r'ruf=([^\s;]+)', txt)
                    result["ruf"] = ruf_match.group(1) if ruf_match else None

                    if "sp=" in txt:
                        sp_match = re.search(r'sp=(\w+)', txt)
                        result["subdomain_policy"] = sp_match.group(1) if sp_match else None

                    break
        except dns.resolver.NoAnswer:
            result["issues"].append("No DMARC TXT record found")
        except dns.resolver.NXDOMAIN:
            result["issues"].append("DMARC subdomain does not exist")
        except Exception as e:
            result["issues"].append(f"DMARC resolution error: {str(e)}")

        return result

    def _create_dmarc_findings(self, dmarc_result: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        if not dmarc_result["exists"]:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="Missing DMARC Record",
                description="No DMARC (Domain-based Message Authentication, Reporting & Conformance) record found. Your domain has no email authentication enforcement policy.",
                severity="CRITICAL",
                category="DMARC",
                remediation="Create a DMARC record: v=DMARC1; p=quarantine; pct=100; rua=mailto:dmarc@yourdomain.com. Start with p=none, monitor, then move to p=quarantine, then p=reject.",
                cvss_score=8.5,
                is_passed=False,
            ))
        else:
            policy = dmarc_result.get("policy", "none")
            if policy == "none":
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="DMARC Policy Set to None",
                    description="DMARC record exists but policy is 'none', meaning no enforcement is applied to failed authentication",
                    severity="MEDIUM",
                    category="DMARC",
                    remediation="After monitoring, change DMARC policy from p=none to p=quarantine, then to p=reject when confident legitimate email won't be affected",
                    cvss_score=5.0,
                    is_passed=False,
                    evidence={"dmarc_record": dmarc_result["record"]},
                ))
            elif policy == "quarantine":
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="DMARC Policy: Quarantine",
                    description="DMARC is configured with quarantine policy - failed emails will be marked as spam",
                    severity="LOW",
                    category="DMARC",
                    remediation="Consider upgrading to p=reject for stronger enforcement once email authentication is validated",
                    is_passed=True,
                ))
            elif policy == "reject":
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="DMARC Policy: Reject",
                    description="DMARC is configured with reject policy - strong email authentication enforcement",
                    severity="INFO",
                    category="DMARC",
                    remediation="No remediation needed. DMARC is properly enforced.",
                    is_passed=True,
                ))

            if not dmarc_result.get("rua"):
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="DMARC Reporting Not Configured",
                    description="DMARC record does not include rua (aggregate report) address, reducing visibility into email authentication issues",
                    severity="LOW",
                    category="DMARC",
                    remediation="Add rua=mailto:dmarc-reports@yourdomain.com to receive DMARC aggregate reports",
                    is_passed=False,
                ))

        return findings

    async def _check_mx(self) -> Dict[str, Any]:
        result = {"exists": False, "records": [], "count": 0, "has_backup": False, "issues": []}
        try:
            resolver = dns.resolver.Resolver()
            resolver.timeout = 3
            resolver.lifetime = 3

            answers = resolver.resolve(self.domain, "MX")
            mx_records = []
            for rdata in answers:
                mx_records.append({
                    "preference": rdata.preference,
                    "exchange": str(rdata.exchange).rstrip("."),
                })

            mx_records.sort(key=lambda x: x["preference"])
            result["exists"] = len(mx_records) > 0
            result["records"] = mx_records
            result["count"] = len(mx_records)

            if len(mx_records) > 1:
                result["has_backup"] = True
            elif len(mx_records) == 1:
                result["issues"].append("Only one MX server configured - no redundancy")
            else:
                result["issues"].append("No MX records found")

            for mx in mx_records:
                if mx["preference"] < 10:
                    result["highest_priority"] = mx["exchange"]

        except dns.resolver.NoAnswer:
            result["issues"].append("No MX records found for this domain")
        except dns.resolver.NXDOMAIN:
            result["issues"].append("Domain does not exist")
        except Exception as e:
            result["issues"].append(f"MX resolution error: {str(e)}")

        return result

    def _create_mx_findings(self, mx_result: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        if not mx_result["exists"]:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="No MX Records Configured",
                description="No MX records found for this domain, meaning it cannot receive emails",
                severity="HIGH",
                category="MX Records",
                remediation="Configure MX records pointing to your email service provider with appropriate priority values",
                is_passed=False,
            ))
        else:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title=f"MX Records Found ({mx_result['count']} servers)",
                description=f"Domain has {mx_result['count']} mail server(s) configured. Primary: {mx_result.get('highest_priority', 'N/A')}",
                severity="INFO",
                category="MX Records",
                remediation="No remediation needed.",
                is_passed=True,
            ))

            if not mx_result["has_backup"]:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="No Redundant Mail Server",
                    description="Only one MX server is configured, creating a single point of failure for email delivery",
                    severity="LOW",
                    category="MX Records",
                    remediation="Add a secondary MX server with a higher priority value for redundancy",
                    is_passed=False,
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
