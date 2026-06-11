import re
from urllib.parse import urlparse

DOMAIN_REGEX = re.compile(
    r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
)

IPV4_REGEX = re.compile(
    r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}"
    r"(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
)

IPV6_REGEX = re.compile(
    r"^(?:[A-Fa-f0-9]{1,4}:){7}[A-Fa-f0-9]{1,4}$"
    r"|^::(?:[A-Fa-f0-9]{1,4}:){0,6}[A-Fa-f0-9]{1,4}$"
    r"|^(?:[A-Fa-f0-9]{1,4}:){1,7}:$"
)

URL_REGEX = re.compile(
    r"^https?://"
    r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}"
    r"(?::\d{1,5})?"
    r"(?:/[^\s]*)?$"
)

XSS_PATTERN = re.compile(
    r"<[^>]*>|javascript:|on\w+\s*=|alert\(|prompt\(|confirm\(",
    re.IGNORECASE,
)

SQL_PATTERN = re.compile(
    r"(\b(UNION|SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE)\b)"
    r"|('--)|(--)|(/\*)|(\*/)",
    re.IGNORECASE,
)

CLOUD_PROVIDERS = {"aws", "azure", "gcp"}


def validate_domain(domain: str) -> bool:
    return bool(DOMAIN_REGEX.match(domain.strip()))


def validate_ip(ip: str) -> bool:
    ip = ip.strip()
    return bool(IPV4_REGEX.match(ip)) or bool(IPV6_REGEX.match(ip))


def validate_url(url: str) -> bool:
    url = url.strip()
    if not URL_REGEX.match(url):
        return False
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def sanitize_input(value: str) -> str:
    value = XSS_PATTERN.sub("", value)
    value = SQL_PATTERN.sub("", value)
    return value.strip()


def validate_target(target: str, target_type: str) -> bool:
    target = target.strip()
    target_type = target_type.strip().lower()
    if target_type == "domain":
        return validate_domain(target)
    elif target_type == "ip":
        return validate_ip(target)
    elif target_type == "url":
        return validate_url(target)
    return False


def validate_cloud_provider(provider: str) -> bool:
    return provider.strip().lower() in CLOUD_PROVIDERS
