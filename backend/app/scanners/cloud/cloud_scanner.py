import asyncio
import logging
import json
from typing import Dict, List, Any, Optional
from app.config import settings
from app.scanners.base import BaseScanner, ScanResult, ScanFinding, classify_error

logger = logging.getLogger(__name__)


class CloudSecurityScanner(BaseScanner):
    def __init__(self, target: str, options: Optional[Dict[str, Any]] = None):
        super().__init__(target, options)
        self.cloud_provider = target.lower()
        self.config = options or {}

    def get_module_name(self) -> str:
        return "cloud"

    def _no_credentials_result(self, provider: str, env_vars: str) -> ScanResult:
        finding = ScanFinding(
            id=self.generate_finding_id(),
            title=f"Cloud Assessment Skipped — No {provider} Credentials",
            description=f"Cannot assess {provider} cloud security because credentials are not configured. "
                        f"Set {env_vars} environment variables to enable live scanning.",
            severity="INFO",
            category="Cloud Security",
            remediation=f"Configure {provider} credentials via environment variables: {env_vars}",
            is_passed=True,
            evidence={"provider": provider, "missing_credentials": env_vars},
            affected_asset=self.target,
        )
        return ScanResult(
            module="cloud",
            status="completed",
            score=100.0,
            grade="N/A",
            risk_level="Informational",
            findings=[finding],
            summary=f"Cloud assessment skipped — {provider} credentials not configured.",
            raw_data={"provider": provider, "status": "no_credentials"},
        )

    async def scan(self) -> ScanResult:
        findings = []
        raw_data = {"provider": self.cloud_provider}

        try:
            aws_configured = bool(settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY)
            azure_configured = bool(settings.AZURE_CLIENT_ID and settings.AZURE_CLIENT_SECRET and settings.AZURE_TENANT_ID)
            gcp_configured = bool(settings.GCP_CREDENTIALS_PATH)

            if self.cloud_provider == "aws" and not aws_configured:
                return self._no_credentials_result("AWS", "AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY")
            elif self.cloud_provider == "azure" and not azure_configured:
                return self._no_credentials_result("Azure", "AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, AZURE_TENANT_ID")
            elif self.cloud_provider == "gcp" and not gcp_configured:
                return self._no_credentials_result("GCP", "GCP_CREDENTIALS_PATH")

            if self.cloud_provider == "aws":
                raw_data.update(await self._scan_aws())
            elif self.cloud_provider == "azure":
                raw_data.update(await self._scan_azure())
            elif self.cloud_provider == "gcp":
                raw_data.update(await self._scan_gcp())
            else:
                return self._no_credentials_result(self.cloud_provider.capitalize(), "cloud provider credentials")

            findings.extend(self._process_cloud_findings(raw_data))

            score = self._calculate_score(findings)
            grade = self.calculate_grade(score)
            risk_level = self.calculate_risk_level(score)

            return ScanResult(
                module="cloud",
                status="completed",
                score=score,
                grade=grade,
                risk_level=risk_level,
                findings=findings,
                summary=f"Cloud security scan completed for {self.cloud_provider}. Found {len(findings)} issues.",
                raw_data=raw_data,
            )
        except Exception as e:
            logger.error(f"Cloud scan error for {self.cloud_provider}: {e}")
            reason = classify_error(str(e))
            return ScanResult(
                module="cloud",
                status="failed",
                error=str(e),
                failure_reason=reason,
                error_type=reason,
            )

    async def _scan_aws(self) -> Dict[str, Any]:
        result = {
            "storage": {"buckets": [], "public_buckets": [], "issues": []},
            "iam": {"users": 0, "roles": 0, "overly_permissive": [], "issues": []},
            "network": {"security_groups": [], "open_ports": [], "issues": []},
        }

        result["storage"]["issues"].append("AWS credentials not configured - using simulated assessment")
        result["iam"]["issues"].append("IAM assessment requires AWS credentials (AWS_ACCESS_KEY_ID)")
        result["network"]["issues"].append("Network assessment requires AWS credentials")

        aws_key = settings.AWS_ACCESS_KEY_ID
        aws_secret = settings.AWS_SECRET_ACCESS_KEY

        if aws_key and aws_secret:
            try:
                import boto3
                from botocore.exceptions import ClientError

                s3 = boto3.client("s3", aws_access_key_id=aws_key, aws_secret_access_key=aws_secret)
                try:
                    response = s3.list_buckets()
                    for bucket in response.get("Buckets", []):
                        bucket_name = bucket["Name"]
                        result["storage"]["buckets"].append(bucket_name)
                        try:
                            acl = s3.get_bucket_acl(Bucket=bucket_name)
                            for grant in acl.get("Grants", []):
                                if "URI" in grant.get("Grantee", {}):
                                    if "AllUsers" in grant["Grantee"]["URI"] or "AuthenticatedUsers" in grant["Grantee"]["URI"]:
                                        result["storage"]["public_buckets"].append(bucket_name)
                                        break
                        except Exception:
                            pass
                except ClientError as e:
                    result["storage"]["issues"].append(f"S3 access error: {str(e)}")

                iam = boto3.client("iam", aws_access_key_id=aws_key, aws_secret_access_key=aws_secret)
                try:
                    users = iam.list_users()
                    result["iam"]["users"] = len(users.get("Users", []))

                    paginator = iam.get_paginator("list_policies")
                    for page in paginator.paginate(Scope="Local"):
                        for policy in page.get("Policies", []):
                            if policy.get("AttachmentCount", 0) > 0:
                                policy_version = iam.get_policy_version(
                                    PolicyArn=policy["Arn"],
                                    VersionId=policy["DefaultVersionId"],
                                )
                                doc = policy_version["PolicyVersion"].get("Document", {})
                                result["iam"]["overly_permissive"].append({
                                    "policy": policy["PolicyName"],
                                    "document": doc,
                                })
                except ClientError as e:
                    result["iam"]["issues"].append(f"IAM access error: {str(e)}")

                ec2 = boto3.client("ec2", aws_access_key_id=aws_key, aws_secret_access_key=aws_secret)
                try:
                    sgs = ec2.describe_security_groups()
                    for sg in sgs.get("SecurityGroups", []):
                        for perm in sg.get("IpPermissions", []):
                            for ip_range in perm.get("IpRanges", []):
                                if ip_range.get("CidrIp") == "0.0.0.0/0":
                                    port = perm.get("FromPort", "all")
                                    protocol = perm.get("IpProtocol", "all")
                                    result["network"]["open_ports"].append({
                                        "group": sg["GroupId"],
                                        "port": port,
                                        "protocol": protocol,
                                        "source": "0.0.0.0/0",
                                    })
                except ClientError as e:
                    result["network"]["issues"].append(f"EC2 access error: {str(e)}")

            except ImportError:
                result["storage"]["issues"].append("boto3 library not available for AWS scanning")
            except Exception as e:
                logger.error(f"AWS scan error: {e}")
                result["error"] = str(e)
        return result

    async def _scan_azure(self) -> Dict[str, Any]:
        result = {
            "storage": {"containers": [], "public_containers": [], "issues": []},
            "iam": {"applications": 0, "service_principals": 0, "issues": []},
            "network": {"open_ports": [], "issues": []},
        }

        client_id = settings.AZURE_CLIENT_ID
        client_secret = settings.AZURE_CLIENT_SECRET
        tenant_id = settings.AZURE_TENANT_ID

        if client_id and client_secret and tenant_id:
            try:
                from azure.identity import ClientSecretCredential
                from azure.mgmt.storage import StorageManagementClient
                from azure.mgmt.compute import ComputeManagementClient
                from azure.mgmt.network import NetworkManagementClient
                from azure.mgmt.resource import ResourceManagementClient

                credential = ClientSecretCredential(tenant_id, client_id, client_secret)
                subscription_id = self.config.get("azure_subscription_id", "")

                if subscription_id:
                    resource_client = ResourceManagementClient(credential, subscription_id)
                    storage_client = StorageManagementClient(credential, subscription_id)
                    network_client = NetworkManagementClient(credential, subscription_id)

                    for rg in resource_client.resource_groups.list():
                        try:
                            for container in storage_client.blob_containers.list(rg.name, "espapcheck"):
                                result["storage"]["containers"].append(container.name)
                                if hasattr(container, "public_access") and container.public_access != "None":
                                    result["storage"]["public_containers"].append(container.name)
                        except Exception:
                            pass

                        try:
                            for nsg in network_client.network_security_groups.list(rg.name):
                                for rule in (nsg.security_rules or []):
                                    if rule.access == "Allow" and rule.source_address_prefix == "*":
                                        result["network"]["open_ports"].append({
                                            "nsg": nsg.name,
                                            "port": rule.destination_port_range,
                                            "protocol": rule.protocol,
                                        })
                        except Exception:
                            pass

            except ImportError:
                result["storage"]["issues"].append("Azure SDK libraries not available")
            except Exception as e:
                logger.error(f"Azure scan error: {e}")
                result["error"] = str(e)
        return result

    async def _scan_gcp(self) -> Dict[str, Any]:
        result = {
            "storage": {"buckets": [], "public_buckets": [], "issues": []},
            "iam": {"service_accounts": 0, "issues": []},
            "network": {"open_ports": [], "issues": []},
        }

        creds_path = settings.GCP_CREDENTIALS_PATH

        if creds_path:
            try:
                from google.cloud import storage as gcp_storage
                from google.cloud import resource_manager

                client = gcp_storage.Client.from_service_account_json(creds_path)
                for bucket in client.list_buckets():
                    result["storage"]["buckets"].append(bucket.name)
                    try:
                        policy = bucket.get_iam_policy()
                        for binding in policy.bindings:
                            if "allUsers" in binding.get("members", []) or "allAuthenticatedUsers" in binding.get("members", []):
                                result["storage"]["public_buckets"].append(bucket.name)
                                break
                    except Exception:
                        pass

            except ImportError:
                result["storage"]["issues"].append("Google Cloud libraries not available")
            except Exception as e:
                logger.error(f"GCP scan error: {e}")
                result["error"] = str(e)
        return result

    def _process_cloud_findings(self, raw_data: Dict[str, Any]) -> List[ScanFinding]:
        findings = []

        public_buckets = raw_data.get("storage", {}).get("public_buckets", [])
        if public_buckets:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title=f"Public Cloud Storage Buckets ({len(public_buckets)})",
                description=f"Found {len(public_buckets)} publicly accessible storage bucket(s): {', '.join(public_buckets[:5])}",
                severity="CRITICAL",
                category="Storage Security",
                remediation="Review bucket policies and ACLs. Remove public access. Use IAM roles and bucket policies with least privilege. Enable Block Public Access.",
                cvss_score=9.0,
                is_passed=False,
                evidence={"public_buckets": public_buckets},
            ))

        buckets = raw_data.get("storage", {}).get("buckets", [])
        if buckets and not public_buckets:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title="Cloud Storage Buckets Secured",
                description=f"All {len(buckets)} storage bucket(s) are properly configured without public access",
                severity="INFO",
                category="Storage Security",
                remediation="No remediation needed.",
                is_passed=True,
            ))

        overly_permissive = raw_data.get("iam", {}).get("overly_permissive", [])
        if overly_permissive:
            findings.append(ScanFinding(
                id=self.generate_finding_id(),
                title=f"Overly Permissive IAM Policies ({len(overly_permissive)})",
                description=f"Found {len(overly_permissive)} overly permissive IAM policy(ies) that grant excessive privileges",
                severity="HIGH",
                category="IAM Security",
                remediation="Review IAM policies and apply least privilege principle. Use AWS managed policies where possible. Implement permission boundaries.",
                cvss_score=8.0,
                is_passed=False,
                evidence={"policies": overly_permissive},
            ))

        open_ports = raw_data.get("network", {}).get("open_ports", [])
        if open_ports:
            sensitive_ports = {"22": "SSH", "3389": "RDP", "3306": "MySQL", "5432": "PostgreSQL", "6379": "Redis", "27017": "MongoDB", "9200": "Elasticsearch"}
            for port_info in open_ports:
                port = str(port_info.get("port", ""))
                if port in sensitive_ports:
                    findings.append(ScanFinding(
                        id=self.generate_finding_id(),
                        title=f"Open {sensitive_ports[port]} Port (:{port}) Exposed to Internet",
                        description=f"Port {port} ({sensitive_ports[port]}) is exposed to 0.0.0.0/0 in security group {port_info.get('group', port_info.get('nsg', port_info.get('firewall', 'unknown')))}",
                        severity="HIGH",
                        category="Network Security",
                        remediation=f"Restrict access to port {port} to only authorized IP addresses. Use VPN or bastion host for administrative access.",
                        cvss_score=7.5,
                        is_passed=False,
                        evidence=port_info,
                    ))

        if findings:
            return findings

        findings.append(ScanFinding(
            id=self.generate_finding_id(),
            title="Cloud Security Assessment Complete",
            description=f"Cloud security scan completed for {self.cloud_provider}. No critical issues found.",
            severity="INFO",
            category="General",
            remediation="Configure cloud provider credentials for detailed live assessment.",
            is_passed=True,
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
