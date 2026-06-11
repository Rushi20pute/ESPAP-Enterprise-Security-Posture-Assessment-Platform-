COMPLIANCE_MAPPINGS = {
    "web": {
        "Missing Content-Security-Policy": {
            "nist_csf": [{"id": "PR.PT-2", "name": "Removable Media"}, {"id": "PR.AC-4", "name": "Access Permissions"}],
            "cis": [{"id": "CIS 14.4", "name": "Configure Content Security Policy"}, {"id": "CIS 14.5", "name": "Configure Referrer Policy"}],
            "owasp": [{"id": "OWASP-TOP10-A5", "name": "Security Misconfiguration"}, {"id": "OWASP-TOP10-A6", "name": "Vulnerable Components"}],
            "iso27001": [{"id": "A.14.2.1", "name": "Secure Development Policy"}, {"id": "A.14.2.5", "name": "System Security Testing"}],
        },
        "Missing Strict-Transport-Security": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}, {"id": "PR.AC-3", "name": "Remote Access"}],
            "cis": [{"id": "CIS 14.2", "name": "Configure HSTS"}],
            "owasp": [{"id": "OWASP-TOP10-A3", "name": "Sensitive Data Exposure"}],
            "iso27001": [{"id": "A.13.1.1", "name": "Network Controls"}, {"id": "A.13.2.1", "name": "Information Transfer Policy"}],
        },
        "Missing X-Frame-Options": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}],
            "cis": [{"id": "CIS 14.3", "name": "Configure X-Frame-Options"}],
            "owasp": [{"id": "OWASP-TOP10-A5", "name": "Security Misconfiguration"}],
            "iso27001": [{"id": "A.14.2.1", "name": "Secure Development Policy"}],
        },
        "Missing X-Content-Type-Options": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}],
            "cis": [{"id": "CIS 14.4", "name": "Configure Content Security Policy"}],
            "owasp": [{"id": "OWASP-TOP10-A6", "name": "Vulnerable Components"}],
            "iso27001": [{"id": "A.12.6.1", "name": "Vulnerability Management"}],
        },
        "Missing Referrer-Policy": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}],
            "cis": [{"id": "CIS 14.4", "name": "Configure Content Security Policy"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.2.1", "name": "Information Transfer Policy"}],
        },
        "Missing Permissions-Policy": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}],
            "cis": [{"id": "CIS 14.4", "name": "Configure Content Security Policy"}],
            "owasp": [{"id": "OWASP-TOP10-A5", "name": "Security Misconfiguration"}],
            "iso27001": [{"id": "A.14.2.1", "name": "Secure Development Policy"}],
        },
        "Cookie Missing Secure Flag": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}, {"id": "PR.AC-4", "name": "Access Permissions"}],
            "cis": [{"id": "CIS 3.5", "name": "Configure Cookie Security"}],
            "owasp": [{"id": "OWASP-TOP10-A2", "name": "Broken Authentication"}],
            "iso27001": [{"id": "A.9.2.1", "name": "User Registration"}, {"id": "A.13.2.1", "name": "Information Transfer Policy"}],
        },
        "Cookie Missing HttpOnly Flag": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}],
            "cis": [{"id": "CIS 3.5", "name": "Configure Cookie Security"}],
            "owasp": [{"id": "OWASP-TOP10-A7", "name": "XSS"}],
            "iso27001": [{"id": "A.14.2.1", "name": "Secure Development Policy"}],
        },
        "Cookie Missing SameSite Flag": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}],
            "cis": [{"id": "CIS 3.5", "name": "Configure Cookie Security"}],
            "owasp": [{"id": "OWASP-TOP10-A1", "name": "Broken Access Control"}],
            "iso27001": [{"id": "A.9.2.1", "name": "User Registration"}],
        },
        "Exposed Directory Listing": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "PR.DS-5", "name": "Data Leak Protection"}],
            "cis": [{"id": "CIS 4.1", "name": "Directory Listing Disabled"}],
            "owasp": [{"id": "OWASP-TOP10-A5", "name": "Security Misconfiguration"}],
            "iso27001": [{"id": "A.9.1.2", "name": "Access Control Policy"}],
        },
        "Exposed Admin Panel": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "PR.PT-2", "name": "Removable Media"}],
            "cis": [{"id": "CIS 4.3", "name": "Secure Administrative Access"}],
            "owasp": [{"id": "OWASP-TOP10-A1", "name": "Broken Access Control"}],
            "iso27001": [{"id": "A.9.2.3", "name": "Privilege Management"}],
        },
        "Exposed Sensitive Endpoint": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "PR.DS-5", "name": "Data Leak Protection"}],
            "cis": [{"id": "CIS 4.1", "name": "Directory Listing Disabled"}],
            "owasp": [{"id": "OWASP-TOP10-A5", "name": "Security Misconfiguration"}],
            "iso27001": [{"id": "A.9.1.2", "name": "Access Control Policy"}],
        },
        "HTTP Downgrade Possible": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}, {"id": "PR.AC-3", "name": "Remote Access"}],
            "cis": [{"id": "CIS 14.1", "name": "Enforce HTTPS"}],
            "owasp": [{"id": "OWASP-TOP10-A3", "name": "Sensitive Data Exposure"}],
            "iso27001": [{"id": "A.13.1.1", "name": "Network Controls"}, {"id": "A.13.2.1", "name": "Information Transfer Policy"}],
        },
        "HTTPS Not Enforced": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}, {"id": "PR.AC-3", "name": "Remote Access"}],
            "cis": [{"id": "CIS 14.1", "name": "Enforce HTTPS"}],
            "owasp": [{"id": "OWASP-TOP10-A3", "name": "Sensitive Data Exposure"}],
            "iso27001": [{"id": "A.13.1.1", "name": "Network Controls"}, {"id": "A.13.2.1", "name": "Information Transfer Policy"}],
        },
    },
    "ssl": {
        "TLS 1.0 Enabled": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}, {"id": "PR.AC-3", "name": "Remote Access"}],
            "cis": [{"id": "CIS 3.10", "name": "Disable Weak TLS Versions"}],
            "owasp": [{"id": "OWASP-TOP10-A6", "name": "Vulnerable Components"}],
            "iso27001": [{"id": "A.10.1.1", "name": "Cryptographic Controls"}, {"id": "A.13.2.1", "name": "Information Transfer Policy"}],
        },
        "TLS 1.1 Enabled": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}],
            "cis": [{"id": "CIS 3.10", "name": "Disable Weak TLS Versions"}],
            "owasp": [{"id": "OWASP-TOP10-A6", "name": "Vulnerable Components"}],
            "iso27001": [{"id": "A.10.1.1", "name": "Cryptographic Controls"}],
        },
        "Weak Cipher Suites Supported": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}],
            "cis": [{"id": "CIS 3.10", "name": "Disable Weak TLS Versions"}],
            "owasp": [{"id": "OWASP-TOP10-A6", "name": "Vulnerable Components"}],
            "iso27001": [{"id": "A.10.1.1", "name": "Cryptographic Controls"}],
        },
        "SSL Certificate Expired": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}, {"id": "DE.CM-4", "name": "Monitor Certificates"}],
            "cis": [{"id": "CIS 3.10", "name": "Certificate Lifecycle Management"}],
            "owasp": [{"id": "OWASP-TOP10-A6", "name": "Vulnerable Components"}],
            "iso27001": [{"id": "A.12.6.1", "name": "Vulnerability Management"}],
        },
        "SSL Certificate Expiring Soon": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}, {"id": "DE.CM-4", "name": "Monitor Certificates"}],
            "cis": [{"id": "CIS 3.10", "name": "Certificate Lifecycle Management"}],
            "owasp": [{"id": "OWASP-TOP10-A6", "name": "Vulnerable Components"}],
            "iso27001": [{"id": "A.12.6.1", "name": "Vulnerability Management"}],
        },
        "SSL Certificate Approaching Expiration": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}],
            "cis": [{"id": "CIS 3.10", "name": "Certificate Lifecycle Management"}],
            "owasp": [],
            "iso27001": [{"id": "A.12.6.1", "name": "Vulnerability Management"}],
        },
        "Weak RSA Key": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}],
            "cis": [{"id": "CIS 3.10", "name": "Strong Key Management"}],
            "owasp": [{"id": "OWASP-TOP10-A6", "name": "Vulnerable Components"}],
            "iso27001": [{"id": "A.10.1.1", "name": "Cryptographic Controls"}],
        },
        "Weak Signature Algorithm": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}],
            "cis": [{"id": "CIS 3.10", "name": "Strong Key Management"}],
            "owasp": [{"id": "OWASP-TOP10-A6", "name": "Vulnerable Components"}],
            "iso27001": [{"id": "A.10.1.1", "name": "Cryptographic Controls"}],
        },
        "HSTS Not Implemented": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}, {"id": "PR.AC-3", "name": "Remote Access"}],
            "cis": [{"id": "CIS 14.2", "name": "Configure HSTS"}],
            "owasp": [{"id": "OWASP-TOP10-A3", "name": "Sensitive Data Exposure"}],
            "iso27001": [{"id": "A.13.1.1", "name": "Network Controls"}],
        },
    },
    "email": {
        "Missing SPF Record": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "DE.CM-4", "name": "Monitor Email"}],
            "cis": [{"id": "CIS 3.11", "name": "Configure Email Security"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.2.1", "name": "Information Transfer Policy"}, {"id": "A.13.2.3", "name": "Electronic Messaging"}],
        },
        "Weak SPF Policy": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "DE.CM-4", "name": "Monitor Email"}],
            "cis": [{"id": "CIS 3.11", "name": "Configure Email Security"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.2.1", "name": "Information Transfer Policy"}],
        },
        "Missing DKIM Record": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "DE.CM-4", "name": "Monitor Email"}],
            "cis": [{"id": "CIS 3.11", "name": "Configure Email Security"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.2.1", "name": "Information Transfer Policy"}, {"id": "A.13.2.3", "name": "Electronic Messaging"}],
        },
        "Missing DMARC Record": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "DE.CM-1", "name": "Monitor Email"}],
            "cis": [{"id": "CIS 3.11", "name": "Configure Email Security"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.2.1", "name": "Information Transfer Policy"}, {"id": "A.13.2.3", "name": "Electronic Messaging"}],
        },
        "DMARC Policy Set to None": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "DE.CM-1", "name": "Monitor Email"}],
            "cis": [{"id": "CIS 3.11", "name": "Configure Email Security"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.2.1", "name": "Information Transfer Policy"}],
        },
        "DMARC Reporting Not Configured": {
            "nist_csf": [{"id": "DE.CM-1", "name": "Monitor Email"}],
            "cis": [],
            "owasp": [],
            "iso27001": [{"id": "A.13.2.3", "name": "Electronic Messaging"}],
        },
        "No MX Records Configured": {
            "nist_csf": [{"id": "PR.PT-3", "name": "Redundancy"}, {"id": "DE.CM-4", "name": "Monitor Email"}],
            "cis": [],
            "owasp": [],
            "iso27001": [{"id": "A.17.1.2", "name": "Availability"}],
        },
        "No Redundant Mail Server": {
            "nist_csf": [{"id": "PR.PT-3", "name": "Redundancy"}, {"id": "DE.CM-4", "name": "Monitor Email"}],
            "cis": [{"id": "CIS 3.11", "name": "Configure Email Security"}],
            "owasp": [],
            "iso27001": [{"id": "A.17.1.2", "name": "Availability"}],
        },
    },
    "dns": {
        "DNSSEC Not Enabled": {
            "nist_csf": [{"id": "PR.DS-2", "name": "Data-in-Transit Protection"}, {"id": "PR.AC-4", "name": "Access Permissions"}],
            "cis": [{"id": "CIS 3.7", "name": "Enable DNSSEC"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.1.1", "name": "Network Controls"}, {"id": "A.13.2.1", "name": "Information Transfer Policy"}],
        },
        "Zone Transfer Vulnerable": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "DE.CM-1", "name": "Monitor DNS"}],
            "cis": [{"id": "CIS 3.7", "name": "Restrict Zone Transfers"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.1.1", "name": "Network Controls"}],
        },
        "Exposed Subdomain": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "DE.CM-1", "name": "Monitor DNS"}],
            "cis": [{"id": "CIS 3.7", "name": "DNS Security"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.1.1", "name": "Network Controls"}],
        },
        "Missing DNS Records": {
            "nist_csf": [{"id": "PR.PT-3", "name": "Redundancy"}],
            "cis": [],
            "owasp": [],
            "iso27001": [{"id": "A.17.1.2", "name": "Availability"}],
        },
    },
    "cloud": {
        "Public Bucket Exposure": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "PR.DS-5", "name": "Data Leak Protection"}],
            "cis": [{"id": "CIS 1.1", "name": "Block Public Access"}, {"id": "CIS 1.2", "name": "Configure Bucket Policies"}],
            "owasp": [],
            "iso27001": [{"id": "A.8.2.1", "name": "Data Classification"}, {"id": "A.9.2.3", "name": "Privilege Management"}],
        },
        "Overly Permissive IAM Policy": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "PR.AC-6", "name": "Least Privilege"}],
            "cis": [{"id": "CIS 1.8", "name": "IAM Least Privilege"}, {"id": "CIS 1.9", "name": "IAM Policy Review"}],
            "owasp": [],
            "iso27001": [{"id": "A.9.2.1", "name": "User Registration"}, {"id": "A.9.2.5", "name": "Privilege Review"}],
        },
        "Open Security Group": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "PR.PT-2", "name": "Network Controls"}],
            "cis": [{"id": "CIS 1.4", "name": "Restrict Security Groups"}],
            "owasp": [],
            "iso27001": [{"id": "A.13.1.1", "name": "Network Controls"}],
        },
        "Public Storage Container": {
            "nist_csf": [{"id": "PR.AC-4", "name": "Access Permissions"}, {"id": "PR.DS-5", "name": "Data Leak Protection"}],
            "cis": [{"id": "CIS 1.1", "name": "Block Public Access"}],
            "owasp": [],
            "iso27001": [{"id": "A.8.2.1", "name": "Data Classification"}],
        },
    },
}

FRAMEWORK_INFO = {
    "nist_csf": {
        "name": "NIST Cybersecurity Framework",
        "version": "1.1",
        "description": "Framework for improving critical infrastructure cybersecurity",
    },
    "cis": {
        "name": "CIS Controls",
        "version": "v8",
        "description": "Center for Internet Security Critical Security Controls",
    },
    "owasp": {
        "name": "OWASP Top 10",
        "version": "2021",
        "description": "Open Web Application Security Project Top 10 Web Application Security Risks",
    },
    "iso27001": {
        "name": "ISO/IEC 27001",
        "version": "2022",
        "description": "Information Security Management System Standard",
    },
}


MATURITY_LEVELS = [
    {"level": 1, "name": "Initial", "min_score": 0, "description": "Ad-hoc and reactive security posture"},
    {"level": 2, "name": "Developing", "min_score": 30, "description": "Some security controls implemented but gaps exist"},
    {"level": 3, "name": "Defined", "min_score": 55, "description": "Standardized security processes across key domains"},
    {"level": 4, "name": "Managed", "min_score": 75, "description": "Measured and monitored security posture"},
    {"level": 5, "name": "Optimized", "min_score": 90, "description": "Continuous improvement and proactive security"},
]


SEVERITY_PRIORITY = {
    "CRITICAL": 5,
    "HIGH": 4,
    "MEDIUM": 3,
    "LOW": 2,
    "INFO": 1,
}
