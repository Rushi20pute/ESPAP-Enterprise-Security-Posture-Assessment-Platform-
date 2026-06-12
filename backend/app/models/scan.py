import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.report import Report
    from app.models.user import User


class TargetType(str, Enum):
    DOMAIN = "domain"
    IP = "ip"
    URL = "url"
    CLOUD = "cloud"


class ScanStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"
    CANCELLED = "cancelled"


class ScanType(str, Enum):
    FULL = "full"
    QUICK = "quick"
    WEB = "web"
    SSL = "ssl"
    EMAIL = "email"
    DNS = "dns"
    CLOUD = "cloud"


class ModuleName(str, Enum):
    WEB = "web"
    SSL = "ssl"
    EMAIL = "email"
    DNS = "dns"
    CLOUD = "cloud"


class SeverityLevel(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    target_type: Mapped[str] = mapped_column(String(20), nullable=False)
    target_value: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    scan_type: Mapped[str] = mapped_column(String(20), default="full", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    overall_grade: Mapped[str | None] = mapped_column(String(3), nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(30), nullable=True)
    maturity_level: Mapped[str | None] = mapped_column(String(30), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    created_by_user: Mapped["User"] = relationship("User", back_populates="scans")
    results: Mapped[list["ScanResult"]] = relationship(
        "ScanResult", back_populates="scan", cascade="all, delete-orphan"
    )
    historical_scans: Mapped[list["HistoricalScan"]] = relationship(
        "HistoricalScan", back_populates="scan", cascade="all, delete-orphan"
    )
    reports: Mapped[list["Report"]] = relationship("Report", back_populates="scan")


class ScanResult(Base):
    __tablename__ = "scan_results"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    scan_id: Mapped[str] = mapped_column(String(36), ForeignKey("scans.id"), nullable=False)
    module: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    grade: Mapped[str | None] = mapped_column(String(3), nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(30), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    findings_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    raw_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    scan: Mapped["Scan"] = relationship("Scan", back_populates="results")
    findings: Mapped[list["ScanFinding"]] = relationship(
        "ScanFinding", back_populates="scan_result", cascade="all, delete-orphan"
    )


class ScanFinding(Base):
    __tablename__ = "scan_findings"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    scan_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scan_results.id"), nullable=False
    )
    finding_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(20), default="info", nullable=False)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    remediation: Mapped[str | None] = mapped_column(Text, nullable=True)
    cvss_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    cve_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    owasp_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    compliance_mappings: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_passed: Mapped[bool | None] = mapped_column(default=None, nullable=True)
    is_false_positive: Mapped[bool] = mapped_column(default=False, nullable=False)

    evidence: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    impact: Mapped[str | None] = mapped_column(Text, nullable=True)
    affected_asset: Mapped[str | None] = mapped_column(String(500), nullable=True)
    references: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    scan_result: Mapped["ScanResult"] = relationship("ScanResult", back_populates="findings")
    compliance_controls: Mapped[list["ComplianceMapping"]] = relationship(
        "ComplianceMapping", back_populates="finding"
    )


class HistoricalScan(Base):
    __tablename__ = "historical_scans"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    org_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("organizations.id"), nullable=True)
    scan_id: Mapped[str] = mapped_column(String(36), ForeignKey("scans.id"), nullable=False)
    previous_scan_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    score_delta: Mapped[float | None] = mapped_column(Float, nullable=True)
    grade_change: Mapped[str | None] = mapped_column(String(10), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    scan: Mapped["Scan"] = relationship("Scan", back_populates="historical_scans")
    organization: Mapped["Organization"] = relationship("Organization")


class ScoreHistory(Base):
    __tablename__ = "score_history"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    target_value: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    scan_id: Mapped[str] = mapped_column(String(36), ForeignKey("scans.id"), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    grade: Mapped[str] = mapped_column(String(3), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(30), nullable=False)
    maturity_level: Mapped[str | None] = mapped_column(String(30), nullable=True)
    previous_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_delta: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_findings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    critical_findings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    high_findings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    scan: Mapped["Scan"] = relationship("Scan")
