import asyncio
import logging
from typing import Dict, List, Any, Optional
import dns.resolver
import dns.exception
import dns.zone
import dns.query
import dns.name

from app.scanners.base import BaseScanner, ScanResult, ScanFinding, classify_error

logger = logging.getLogger(__name__)

COMMON_SUBDOMAINS = [
    "www", "mail", "admin", "blog", "api", "app", "dev", "test",
    "stage", "vpn", "remote", "webmail", "smtp", "pop3", "imap",
    "cpanel", "whm", "phpmyadmin", "jenkins", "gitlab", "jira",
    "confluence", "grafana", "prometheus", "kibana", "elastic",
    "monitor", "status", "help", "support", "docs", "wiki",
    "portal", "pay", "payment", "checkout", "login", "auth",
    "sso", "accounts", "profile", "dashboard", "console",
    "aws", "azure", "gcp", "cloud", "cdn", "static",
    "images", "assets", "media", "uploads", "download",
    "backup", "db", "database", "mysql", "redis",
    "ns1", "ns2", "ns3", "dns1", "dns2",
    "mx", "mx1", "mx2", "mail1", "mail2",
]


class DNSSecurityScanner(BaseScanner):
    def __init__(self, target: str, options: Optional[Dict[str, Any]] = None):
        super().__init__(target, options)
        self.domain = target

    def get_module_name(self) -> str:
        return "dns"

    async def scan(self) -> ScanResult:
        findings = []
        raw_data = {}

        try:
            dns_records = await self._check_dns_records()
            raw_data["dns_records"] = dns_records
            findings.extend(self._create_dns_record_findings(dns_records))

            dnssec_result = await self._check_dnssec()
            raw_data["dnssec"] = dnssec_result
            findings.extend(self._create_dnssec_findings(dnssec_result))

            zone_transfer_result = await self._check_zone_transfer()
            raw_data["zone_transfer"] = zone_transfer_result
            findings.extend(self._create_zone_transfer_findings(zone_transfer_result))

            subdomain_result = await self._discover_subdomains()
            raw_data["subdomains"] = subdomain_result
            findings.extend(self._create_subdomain_findings(subdomain_result))

            score = self._calculate_score(findings)
            grade = self.calculate_grade(score)
            risk_level = self.calculate_risk_level(score)

            return ScanResult(
                module="dns",
                status="completed",
                score=score,
                grade=grade,
                risk_level=risk_level,
                findings=findings,
                summary=f"DNS security scan completed for {self.domain}. Found {len(findings)} issues.",
                raw_data=raw_data,
            )
        except Exception as e:
            logger.error(f"DNS scan error for {self.domain}: {e}")
            return ScanResult(
                module="dns",
                status="failed",
                error=str(e),
            )

    async def _check_dns_records(self) -> Dict[str, Any]:
        result = {"records": {}, "missing": [], "misconfigured": []}
        record_types = ["A", "AAAA", "MX", "TXT", "NS", "CNAME"]

        try:
            resolver = dns.resolver.Resolver()
            resolver.timeout = 3
            resolver.lifetime = 3

            nameservers = resolver.nameservers
            result["nameservers"] = nameservers

            def _resolve_one(rt: str) -> tuple:
                try:
                    answers = resolver.resolve(self.domain, rt)
                    records = [str(r) for r in answers]
                    return (rt, records, None)
                except dns.resolver.NoAnswer:
                    return (rt, [], "missing" if rt in ["A", "NS"] else None)
                except dns.resolver.NXDOMAIN:
                    return (rt, [], "missing")
                except Exception as e:
                    return (rt, [], e)

            loop = asyncio.get_event_loop()
            results = await asyncio.gather(*[
                loop.run_in_executor(None, _resolve_one, rt) for rt in record_types
            ])

            for rt, records, err in results:
                result["records"][rt] = records
                if err is None:
                    pass
                elif err == "missing":
                    result["missing"].append(rt)
                else:
                    result["misconfigured"].append({"type": rt, "error": str(err)})

            if "A" in result.get("records", {}) and result["records"]["A"]:
                result["ip_addresses"] = result["records"]["A"]

            if "NS" in result.get("records", {}):
                result["nameservers_list"] = result["records"]["NS"]

        except Exception as e:
            logger.error(f"DNS records check error: {e}")
            result["error"] = str(e)

        return result

    def _create_dns_record_findings(self, dns_records: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        records = dns_records.get("records", {})

        if "A" in records and records["A"]:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="A Records Configured",
                description=f"Domain has {len(records['A'])} A record(s) pointing to: {', '.join(records['A'][:3])}",
                severity="INFO",
                category="DNS Records",
                remediation="No remediation needed.",
                is_passed=True,
            ))

        if "AAAA" in records and records["AAAA"]:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="IPv6 (AAAA) Records Configured",
                description="Domain supports IPv6 connectivity via AAAA records",
                severity="INFO",
                category="DNS Records",
                remediation="No remediation needed.",
                is_passed=True,
            ))
        else:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="IPv6 (AAAA) Records Not Configured",
                description="Domain does not have AAAA records for IPv6 connectivity",
                severity="LOW",
                category="DNS Records",
                remediation="Consider adding AAAA records for IPv6 support if your infrastructure supports it",
                is_passed=False,
            ))

        if "MX" in records and records["MX"]:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="MX Records Configured",
                description=f"Domain has {len(records['MX'])} MX record(s) for email routing",
                severity="INFO",
                category="DNS Records",
                remediation="No remediation needed.",
                is_passed=True,
            ))

        if "NS" in records and records["NS"]:
            ns_count = len(records["NS"])
            if ns_count < 2:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="Few Nameservers",
                    description=f"Only {ns_count} nameserver(s) configured. Minimum 2 recommended for redundancy.",
                    severity="LOW",
                    category="DNS Records",
                    remediation="Configure at least 2 nameservers for DNS redundancy",
                    is_passed=False,
                ))
            else:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Nameservers Properly Configured ({ns_count})",
                    description=f"Domain has {ns_count} nameservers for redundancy",
                    severity="INFO",
                    category="DNS Records",
                    remediation="No remediation needed.",
                    is_passed=True,
                ))

        if dns_records.get("misconfigured"):
            for item in dns_records["misconfigured"]:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"DNS {item['type']} Record Misconfigured",
                    description=f"Error with {item['type']} record: {item['error']}",
                    severity="MEDIUM",
                    category="DNS Records",
                    remediation=f"Review and fix {item['type']} record configuration",
                    is_passed=False,
                ))

        return findings

    async def _check_dnssec(self) -> Dict[str, Any]:
        result = {"enabled": False, "records": [], "algorithms": [], "issues": []}
        try:
            resolver = dns.resolver.Resolver()
            resolver.timeout = 3
            resolver.lifetime = 3

            try:
                dnssec_domain = self.domain
                answers = resolver.resolve(dnssec_domain, "DNSKEY", raise_on_no_answer=False)
                if answers:
                    result["enabled"] = True
                    for rdata in answers:
                        result["records"].append(str(rdata))
                        if hasattr(rdata, "algorithm"):
                            result["algorithms"].append(rdata.algorithm)
            except dns.resolver.NoAnswer:
                result["issues"].append("No DNSKEY records found")
            except dns.resolver.NXDOMAIN:
                result["issues"].append("DNSSEC not configured at domain level")
            except Exception as e:
                result["issues"].append(f"DNSSEC check error: {str(e)}")

            try:
                answers = resolver.resolve(dnssec_domain, "DS", raise_on_no_answer=False)
                if answers:
                    result["ds_records"] = [str(r) for r in answers]
            except Exception:
                pass

        except Exception as e:
            result["issues"].append(f"DNSSEC resolution error: {str(e)}")

        return result

    def _create_dnssec_findings(self, dnssec_result: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        if not dnssec_result["enabled"]:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="DNSSEC Not Enabled",
                description="DNSSEC (DNS Security Extensions) is not enabled for this domain. This allows DNS spoofing and cache poisoning attacks.",
                severity="HIGH",
                category="DNS Security",
                remediation="Enable DNSSEC with your DNS provider. Generate DNSSEC signing keys and publish DS records in the parent zone.",
                cvss_score=6.5,
                is_passed=False,
            ))
        else:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="DNSSEC Enabled",
                description="DNSSEC is properly configured, protecting against DNS spoofing and cache poisoning",
                severity="INFO",
                category="DNS Security",
                remediation="No remediation needed. Continue monitoring DNSSEC key expiration and rotation.",
                is_passed=True,
            ))

        return findings

    async def _check_zone_transfer(self) -> Dict[str, Any]:
        result = {"vulnerable": False, "tested_nameservers": [], "issues": []}
        try:
            resolver = dns.resolver.Resolver()
            resolver.timeout = 3
            resolver.lifetime = 3

            try:
                ns_answers = resolver.resolve(self.domain, "NS")
                for ns_rdata in ns_answers:
                    ns = str(ns_rdata).rstrip(".")
                    result["tested_nameservers"].append(ns)

                    try:
                        ns_ip_answers = resolver.resolve(ns, "A")
                        for ns_ip in ns_ip_answers:
                            ns_ip_str = str(ns_ip)
                            try:
                                zone = dns.zone.from_xfr(dns.query.xfr(ns_ip_str, self.domain, timeout=5, lifetime=10))
                                if zone and len(zone.nodes) > 0:
                                    result["vulnerable"] = True
                                    result["vulnerable_ns"] = ns
                                    result["zone_data"] = {str(k): str(v) for k, v in zone.nodes.items()[:10]}
                                    result["issues"].append(f"Zone transfer allowed on {ns} ({ns_ip_str})")
                            except Exception:
                                continue
                    except Exception:
                        continue
            except Exception as e:
                result["issues"].append(f"NS resolution error: {str(e)}")

        except Exception as e:
            result["issues"].append(f"Zone transfer check error: {str(e)}")

        return result

    def _create_zone_transfer_findings(self, zone_transfer_result: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        if zone_transfer_result["vulnerable"]:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="DNS Zone Transfer Vulnerable",
                description=f"DNS zone transfer (AXFR) is allowed on {zone_transfer_result.get('vulnerable_ns', 'unknown')}. This exposes all DNS records to potential attackers.",
                severity="CRITICAL",
                category="DNS Security",
                remediation="Restrict DNS zone transfers to authorized secondary nameservers only. Use TSIG or IP-based restrictions.",
                cvss_score=8.0,
                is_passed=False,
                evidence={"tested_nameservers": zone_transfer_result["tested_nameservers"]},
            ))
        else:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="Zone Transfer Security OK",
                description=f"Zone transfer not allowed on tested nameservers ({len(zone_transfer_result['tested_nameservers'])} tested)",
                severity="INFO",
                category="DNS Security",
                remediation="No remediation needed.",
                is_passed=True,
            ))

        return findings

    async def _discover_subdomains(self) -> Dict[str, Any]:
        result = {"found": [], "total_tested": 0, "total_found": 0}
        semaphore = asyncio.Semaphore(10)

        def _check_one(fqdn: str, sd: str) -> dict:
            res = dns.resolver.Resolver()
            res.timeout = 2
            res.lifetime = 2
            try:
                answers = res.resolve(fqdn, "A")
                if answers:
                    return {"subdomain": sd, "fqdn": fqdn, "ips": [str(r) for r in answers]}
            except Exception:
                pass
            return None

        async def _check_with_semaphore(fqdn: str, sd: str) -> dict:
            async with semaphore:
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, _check_one, fqdn, sd)

        try:
            tasks = [
                _check_with_semaphore(f"{sd}.{self.domain}", sd)
                for sd in COMMON_SUBDOMAINS
            ]
            results = await asyncio.gather(*tasks)
            found = [r for r in results if r is not None]
            result["found"] = found
            result["total_tested"] = len(COMMON_SUBDOMAINS)
            result["total_found"] = len(found)
        except Exception as e:
            logger.error(f"Subdomain discovery error: {e}")

        return result

    def _create_subdomain_findings(self, subdomain_result: Dict[str, Any]) -> List[ScanFinding]:
        findings = []
        found = subdomain_result.get("found", [])

        if found:
            exposed_sensitive = [s for s in found if s["subdomain"] in [
                "admin", "jenkins", "jira", "grafana", "prometheus",
                "phpmyadmin", "cpanel", "whm", "db", "database"
            ]]

            if exposed_sensitive:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Sensitive Subdomains Discovered ({len(exposed_sensitive)})",
                    description=f"Found potentially sensitive subdomains: {', '.join(s['subdomain'] for s in exposed_sensitive)}",
                    severity="HIGH",
                    category="Subdomain Intelligence",
                    remediation="Review and restrict access to sensitive subdomains. Implement authentication and consider using internal DNS for internal services.",
                    is_passed=False,
                    evidence={"sensitive": [s["subdomain"] for s in exposed_sensitive]},
                ))

            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title=f"Subdomain Discovery: {len(found)} Found",
                description=f"Discovered {len(found)} subdomain(s) out of {subdomain_result['total_tested']} tested via passive DNS enumeration",
                severity="INFO",
                category="Subdomain Intelligence",
                remediation="Review discovered subdomains and ensure appropriate security controls are in place for each",
                is_passed=True,
                evidence={"subdomains": [s["subdomain"] for s in found]},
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
