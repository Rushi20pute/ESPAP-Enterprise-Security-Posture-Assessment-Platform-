import asyncio
import logging
import socket
import ssl
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
import httpx

from app.scanners.base import BaseScanner, ScanResult, ScanFinding, classify_error

logger = logging.getLogger(__name__)

TLS_VERSIONS = {
    "TLS 1.0": ssl.TLSVersion.TLSv1,
    "TLS 1.1": ssl.TLSVersion.TLSv1_1,
    "TLS 1.2": ssl.TLSVersion.TLSv1_2,
    "TLS 1.3": ssl.TLSVersion.TLSv1_3,
}

WEAK_CIPHERS = [
    "RC4", "DES", "3DES", "MD5", "EXPORT", "NULL",
    "aNULL", "eNULL", "LOW", "MEDIUM",
    "CBC", "SHA1",
]

STRONG_CIPHERS = [
    "TLS_AES_256_GCM_SHA384",
    "TLS_AES_128_GCM_SHA256",
    "TLS_CHACHA20_POLY1305_SHA256",
    "ECDHE-RSA-AES256-GCM-SHA384",
    "ECDHE-RSA-AES128-GCM-SHA256",
    "ECDHE-ECDSA-AES256-GCM-SHA384",
    "ECDHE-ECDSA-AES128-GCM-SHA256",
]


class SSLScanner(BaseScanner):
    def __init__(self, target: str, options: Optional[Dict[str, Any]] = None):
        super().__init__(target, options)
        self.hostname = self._extract_hostname(target)
        self.port = 443

    def get_module_name(self) -> str:
        return "ssl"

    def _extract_hostname(self, target: str) -> str:
        from urllib.parse import urlparse
        if target.startswith(("http://", "https://")):
            parsed = urlparse(target)
            return parsed.hostname or target
        parts = target.split(":")
        return parts[0]

    async def scan(self) -> ScanResult:
        findings = []
        raw_data = {}
        error_details = None

        try:
            tls_info = await self._check_tls_version()
            raw_data["tls_versions"] = tls_info
            any_tls_connected = any(tls_info.values())
            findings.extend(self._create_tls_findings(tls_info, any_tls_connected))

            cipher_info = await self._check_ciphers()
            raw_data["ciphers"] = cipher_info
            findings.extend(self._create_cipher_findings(cipher_info))

            cert_info = await self._get_certificate_info()
            raw_data["certificate"] = cert_info
            cert_retrieved = cert_info.get("retrieved", False)
            findings.extend(self._create_certificate_findings(cert_info))

            hsts_findings = await self._check_hsts()
            findings.extend(hsts_findings)

            score = self._calculate_score(
                findings,
                tls_connected=any_tls_connected,
                cert_retrieved=cert_retrieved,
            )
            grade = self._calculate_ssl_grade(score, findings)
            risk_level = self.calculate_risk_level(score)
            module_confidence = self._calculate_module_confidence(
                any_tls_connected, cert_retrieved
            )

            validation = {
                "tls_connected": any_tls_connected,
                "cert_retrieved": cert_retrieved,
                "module_confidence": module_confidence,
                "validation_coverage": (
                    "full" if any_tls_connected and cert_retrieved else
                    "partial" if any_tls_connected else
                    "none"
                ),
            }
            raw_data["validation"] = validation

            return ScanResult(
                module="ssl",
                status="completed",
                score=score,
                grade=grade,
                risk_level=risk_level,
                findings=findings,
                summary=f"SSL/TLS scan completed for {self.hostname}. Grade: {grade}",
                raw_data=raw_data,
            )
        except Exception as e:
            logger.error(f"SSL scan error for {self.hostname}: {e}")
            reason = classify_error(str(e))
            error_details = str(e)
            return ScanResult(
                module="ssl",
                status="failed",
                error=str(e),
                failure_reason=reason,
                error_type=reason,
                summary=f"SSL/TLS scan failed for {self.hostname}: {reason}",
                raw_data={"error": str(e), "failure_reason": reason, "error_type": reason},
            )

    def _calculate_module_confidence(self, tls_connected: bool, cert_retrieved: bool) -> float:
        if tls_connected and cert_retrieved:
            return 1.0
        if tls_connected:
            return 0.6
        return 0.1

    async def _check_tls_version(self) -> Dict[str, bool]:
        async def _check_single(version_name: str, version: int) -> tuple:
            try:
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                context.minimum_version = version
                context.maximum_version = version

                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(
                        self.hostname,
                        self.port,
                        ssl=context,
                    ),
                    timeout=5.0,
                )
                writer.close()
                await writer.wait_closed()
                return (version_name, True)
            except Exception:
                return (version_name, False)

        results_list = await asyncio.gather(*[
            _check_single(name, ver) for name, ver in TLS_VERSIONS.items()
        ])
        return dict(results_list)

    def _create_tls_findings(self, tls_info: Dict[str, bool], any_tls_connected: bool) -> List[ScanFinding]:
        findings = []

        if not any_tls_connected:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="TLS Capability Unknown",
                description=f"No TLS version could be verified on {self.hostname}:{self.port}. The target may not support TLS, or the connection was refused.",
                severity="INFO",
                category="TLS Configuration",
                remediation="Verify the target is running a TLS-enabled service on port 443.",
                is_passed=True,
            ))
            return findings

        if tls_info.get("TLS 1.0", False):
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="TLS 1.0 Enabled",
                description="TLS 1.0 is a deprecated protocol version with known security vulnerabilities including POODLE and BEAST attacks",
                severity="HIGH",
                category="TLS Configuration",
                remediation="Disable TLS 1.0 immediately. Use TLS 1.2 or TLS 1.3 exclusively.",
                cvss_score=6.5,
                is_passed=False,
            ))

        if tls_info.get("TLS 1.1", False):
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="TLS 1.1 Enabled",
                description="TLS 1.1 is a deprecated protocol version with known security weaknesses",
                severity="MEDIUM",
                category="TLS Configuration",
                remediation="Disable TLS 1.1. Upgrade to TLS 1.2 or TLS 1.3.",
                cvss_score=5.0,
                is_passed=False,
            ))

        if tls_info.get("TLS 1.2", True):
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="TLS 1.2 Supported",
                description="TLS 1.2 is currently considered secure when properly configured",
                severity="INFO",
                category="TLS Configuration",
                remediation="No remediation needed. Ensure strong cipher suites are used.",
                is_passed=True,
            ))

        if tls_info.get("TLS 1.3", False):
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="TLS 1.3 Supported",
                description="TLS 1.3 is the latest secure protocol version with modern cryptography",
                severity="INFO",
                category="TLS Configuration",
                remediation="No remediation needed. TLS 1.3 implementation is excellent.",
                is_passed=True,
            ))
        else:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="TLS 1.3 Not Supported",
                description="TLS 1.3 provides significant security and performance improvements over older versions",
                severity="LOW",
                category="TLS Configuration",
                remediation="Enable TLS 1.3 support to benefit from the latest security improvements.",
                is_passed=False,
            ))

        return findings

    async def _check_ciphers(self) -> Dict[str, Any]:
        cipher_info = {"weak": [], "strong": [], "supported": []}
        try:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE

            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(
                    self.hostname,
                    self.port,
                    ssl=context,
                ),
                timeout=5.0,
            )

            cipher = writer.get_extra_info("ssl_cipher")
            if cipher:
                cipher_info["current"] = cipher[0] if isinstance(cipher, tuple) else cipher
                cipher_name = str(cipher[0] if isinstance(cipher, tuple) else cipher)
                cipher_info["supported"].append(cipher_name)
                for weak in WEAK_CIPHERS:
                    if weak.lower() in cipher_name.lower():
                        cipher_info["weak"].append(cipher_name)
                        break
                else:
                    if any(s in cipher_name for s in ["AES", "CHACHA20", "GCM", "ECDHE"]):
                        cipher_info["strong"].append(cipher_name)

            writer.close()
            await writer.wait_closed()
        except Exception as e:
            logger.warning(f"Cipher check error: {e}")

        return cipher_info

    def _create_cipher_findings(self, cipher_info: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        if cipher_info.get("weak"):
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="Weak Cipher Suites Supported",
                description=f"Weak cipher suites detected: {', '.join(cipher_info['weak'])}. These ciphers are vulnerable to various attacks.",
                severity="HIGH",
                category="Cipher Analysis",
                remediation="Disable all weak cipher suites. Enable only strong ciphers like TLS_AES_256_GCM_SHA384, TLS_CHACHA20_POLY1305_SHA256.",
                cvss_score=7.5,
                is_passed=False,
                evidence={"weak_ciphers": cipher_info["weak"]},
            ))

        current = cipher_info.get("current", "")
        if current and not any(w.lower() in current.lower() for w in WEAK_CIPHERS):
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="Strong Cipher in Use",
                description=f"Current cipher is strong: {current}",
                severity="INFO",
                category="Cipher Analysis",
                remediation="No remediation needed.",
                is_passed=True,
            ))

        return findings

    async def _get_certificate_info(self) -> Dict[str, Any]:
        cert_info = {
            "retrieved": False,
            "subject": None,
            "issuer": None,
            "valid_from": None,
            "valid_to": None,
            "serial_number": None,
            "signature_algorithm": None,
            "key_length": None,
            "key_type": None,
            "is_expired": None,
            "days_remaining": None,
        }
        try:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE

            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(
                    self.hostname,
                    self.port,
                    ssl=context,
                ),
                timeout=5.0,
            )

            sock = writer.transport.get_extra_info("ssl_object")
            if sock:
                der_cert = sock.getpeercert(binary_form=True)
                if der_cert:
                    cert = x509.load_der_x509_certificate(der_cert)
                    cert_info["retrieved"] = True

                    try:
                        cert_info["subject"] = {
                            "CN": cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value,
                            "O": cert.subject.get_attributes_for_oid(NameOID.ORGANIZATION_NAME)[0].value if cert.subject.get_attributes_for_oid(NameOID.ORGANIZATION_NAME) else None,
                        }
                    except Exception:
                        cert_info["subject"] = {"CN": str(cert.subject)}

                    try:
                        cert_info["issuer"] = {
                            "CN": cert.issuer.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value,
                            "O": cert.issuer.get_attributes_for_oid(NameOID.ORGANIZATION_NAME)[0].value if cert.issuer.get_attributes_for_oid(NameOID.ORGANIZATION_NAME) else None,
                        }
                    except Exception:
                        cert_info["issuer"] = {"CN": str(cert.issuer)}

                    if hasattr(cert, "not_valid_before_utc"):
                        cert_info["valid_from"] = cert.not_valid_before_utc.isoformat()
                    else:
                        cert_info["valid_from"] = cert.not_valid_before.isoformat()
                    if hasattr(cert, "not_valid_after_utc"):
                        cert_info["valid_to"] = cert.not_valid_after_utc.isoformat()
                    else:
                        cert_info["valid_to"] = cert.not_valid_after.isoformat()
                    cert_info["serial_number"] = str(cert.serial_number)

                    sig_algo_obj = getattr(cert, "signature_algorithm_oid", None)
                    if sig_algo_obj is not None:
                        sig_algo = getattr(sig_algo_obj, "_name", None) or str(sig_algo_obj)
                    else:
                        sig_algo = str(cert.signature_algorithm_oid)
                    cert_info["signature_algorithm"] = sig_algo

                    pub_key = cert.public_key()
                    try:
                        from cryptography.hazmat.primitives.asymmetric import rsa, ec
                        if isinstance(pub_key, rsa.RSAPublicKey):
                            cert_info["key_length"] = pub_key.key_size
                            cert_info["key_type"] = "RSA"
                        elif isinstance(pub_key, ec.EllipticCurvePublicKey):
                            cert_info["key_length"] = pub_key.curve.key_size
                            cert_info["key_type"] = "EC"
                    except Exception:
                        pass

                    now = datetime.utcnow()
                    if hasattr(cert, "not_valid_after_utc"):
                        valid_until = cert.not_valid_after_utc
                    else:
                        valid_until = cert.not_valid_after
                    if valid_until < now:
                        cert_info["is_expired"] = True
                        cert_info["days_remaining"] = 0
                    else:
                        cert_info["days_remaining"] = (valid_until - now).days

            writer.close()
            await writer.wait_closed()
        except Exception as e:
            logger.warning(f"Certificate info error: {e}")

        return cert_info

    def _create_certificate_findings(self, cert_info: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        if not cert_info.get("retrieved", False):
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="Certificate Information Unavailable",
                description=f"TLS certificate could not be retrieved from {self.hostname}:{self.port}. The target may not be running a TLS service, or the connection was refused.",
                severity="INFO",
                category="Certificate Analysis",
                remediation="Verify the target is running a TLS-enabled service on port 443.",
                is_passed=True,
                evidence={"error": "Certificate could not be retrieved", "target": self.hostname},
            ))
            return findings

        if cert_info.get("is_expired", False):
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="SSL Certificate Expired",
                description=f"SSL certificate for {self.hostname} has expired. Expired certificates cause trust warnings and service disruptions.",
                severity="CRITICAL",
                category="Certificate Analysis",
                remediation="Renew the SSL certificate immediately with a trusted Certificate Authority.",
                cvss_score=8.5,
                is_passed=False,
                evidence=cert_info,
            ))
        else:
            days = cert_info.get("days_remaining")
            if days is not None and days < 30:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="SSL Certificate Expiring Soon",
                    description=f"SSL certificate expires in {days} days. Immediate renewal required.",
                    severity="HIGH",
                    category="Certificate Analysis",
                    remediation=f"Renew the SSL certificate within {days} days to prevent expiration.",
                    cvss_score=7.0,
                    is_passed=False,
                    evidence=cert_info,
                ))
            elif days is not None and days < 90:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="SSL Certificate Approaching Expiration",
                    description=f"SSL certificate expires in {days} days. Schedule renewal soon.",
                    severity="MEDIUM",
                    category="Certificate Analysis",
                    remediation=f"Plan certificate renewal within the next {days} days.",
                    is_passed=False,
                    evidence=cert_info,
                ))
            elif days is not None:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title="SSL Certificate Valid",
                    description=f"SSL certificate is valid for {days} more days",
                    severity="INFO",
                    category="Certificate Analysis",
                    remediation="No remediation needed. Continue monitoring certificate expiration.",
                    is_passed=True,
                ))

        key_length = cert_info.get("key_length")
        key_type = cert_info.get("key_type", "Unknown")
        if key_length is not None and key_length > 0:
            if key_type == "RSA" and key_length < 2048:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Weak RSA Key Length: {key_length} bits",
                    description=f"RSA key length of {key_length} bits is below the minimum recommended 2048 bits",
                    severity="HIGH",
                    category="Certificate Analysis",
                    remediation="Generate a new RSA key pair with at least 2048 bits (4096 recommended)",
                    cvss_score=6.5,
                    is_passed=False,
                ))
            else:
                findings.append(ScanFinding(
                    id=self.generate_finding_id(),
                    title=f"Strong Key Length: {key_length} bits",
                    description=f"Certificate uses {key_type} key with adequate length of {key_length} bits",
                    severity="INFO",
                    category="Certificate Analysis",
                    remediation="No remediation needed.",
                    is_passed=True,
                ))

        sig_algo = cert_info.get("signature_algorithm") or ""
        if sig_algo and ("sha1" in sig_algo.lower() or "md5" in sig_algo.lower()):
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title=f"Weak Signature Algorithm: {sig_algo}",
                description=f"Certificate uses deprecated {sig_algo} signature algorithm",
                severity="HIGH",
                category="Certificate Analysis",
                remediation="Reissue certificate with SHA-256 or stronger signature algorithm",
                cvss_score=6.0,
                is_passed=False,
            ))

        return findings

    async def _check_hsts(self) -> List[ScanFinding]:
        findings = []
        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=8.0, verify=False) as client:
                url = f"https://{self.hostname}"
                response = await client.get(url)
                hsts = response.headers.get("strict-transport-security", "")

                if hsts:
                    findings.append(ScanFinding(
                        id=self.generate_finding_id(),
                        title="HSTS Implemented",
                        description="HTTP Strict Transport Security is properly configured",
                        severity="INFO",
                        category="HTTPS Security",
                        remediation="No remediation needed.",
                        is_passed=True,
                        evidence={"hsts_value": hsts},
                    ))
                else:
                    findings.append(ScanFinding(
                        id=self.generate_finding_id(),
                        title="HSTS Not Implemented",
                        description="HTTP Strict Transport Security header is missing. This allows SSL stripping attacks.",
                        severity="MEDIUM",
                        category="HTTPS Security",
                        remediation="Implement Strict-Transport-Security header with max-age=31536000; includeSubDomains; preload",
                        cvss_score=5.5,
                        is_passed=False,
                    ))
        except Exception as e:
            logger.warning(f"HSTS check error: {e}")

        return findings

    def _calculate_score(
        self,
        findings: List[ScanFinding],
        tls_connected: bool = True,
        cert_retrieved: bool = True,
    ) -> float:
        severity_weights = {"CRITICAL": 40, "HIGH": 25, "MEDIUM": 15, "LOW": 5, "INFO": 0}

        if not tls_connected:
            max_score = 40.0
        elif not cert_retrieved:
            max_score = 65.0
        else:
            max_score = 100.0

        penalty = 0.0
        for f in findings:
            if not f.is_passed:
                penalty += severity_weights.get(f.severity.upper(), 5)

        score = max(0, max_score - penalty)
        return round(score, 2)

    def _calculate_ssl_grade(self, score: float, findings: List[ScanFinding]) -> str:
        if score >= 95:
            for f in findings:
                if f.title == "TLS 1.3 Supported" and f.is_passed:
                    return "A+"
            return "A"
        elif score >= 85:
            return "A"
        elif score >= 75:
            return "B"
        elif score >= 65:
            return "C"
        elif score >= 50:
            return "D"
        else:
            return "F"
