import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, func

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.scan import Scan, ScanFinding
    from app.models.user import User


class ReportType(str, Enum):
    EXECUTIVE = "executive"
    TECHNICAL = "technical"
    COMPLIANCE = "compliance"


class ReportFormat(str, Enum):
    PDF = "pdf"
    HTML = "html"
    JSON = "json"


class ComplianceFramework(str, Enum):
    NIST_CSF = "nist_csf"
    CIS = "cis"
    OWASP = "owasp"
    ISO27001 = "iso27001"


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    scan_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("scans.id"), nullable=True
    )
    org_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("organizations.id"), nullable=True
    )
    type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    format: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    download_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )

    scan: Mapped["Scan"] = relationship("Scan", back_populates="reports")
    organization: Mapped["Organization"] = relationship("Organization")
    created_by_user: Mapped["User"] = relationship("User", back_populates="reports")


class ComplianceMapping(Base):
    __tablename__ = "compliance_mappings"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    framework: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    control_id: Mapped[str] = mapped_column(String(100), nullable=False)
    control_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    severity: Mapped[str | None] = mapped_column(String(50), nullable=True)
    finding_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("scan_findings.id"), nullable=True
    )

    finding: Mapped["ScanFinding"] = relationship("ScanFinding", back_populates="compliance_controls")
