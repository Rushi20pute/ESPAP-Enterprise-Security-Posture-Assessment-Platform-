from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime
from uuid import UUID


class ScanCreateRequest(BaseModel):
    target_type: str
    target_value: str
    scan_type: str
    options: Optional[dict] = None

    @field_validator("target_type")
    @classmethod
    def validate_target_type(cls, v: str) -> str:
        allowed = ("domain", "ip", "url", "cloud", "auto")
        if v not in allowed:
            raise ValueError(f"target_type must be one of {allowed}")
        return v

    @field_validator("scan_type")
    @classmethod
    def validate_scan_type(cls, v: str) -> str:
        allowed = ("full", "quick", "web", "ssl", "email", "dns", "cloud")
        if v not in allowed:
            raise ValueError(f"scan_type must be one of {allowed}")
        return v


class ScanFindingResponse(BaseModel):
    id: UUID
    finding_id: str
    title: str
    description: str
    severity: str
    category: str
    remediation: Optional[str] = None
    cvss_score: Optional[float] = None
    is_passed: bool
    compliance_mappings: Optional[dict] = None

    model_config = {"from_attributes": True}


class ScanResultResponse(BaseModel):
    module: str
    status: str
    score: Optional[float] = None
    grade: Optional[str] = None
    risk_level: Optional[str] = None
    findings: list[ScanFindingResponse] = []
    summary: Optional[dict] = None

    model_config = {"from_attributes": True}


class ScanResponse(BaseModel):
    id: UUID
    target_type: str
    target_value: str
    scan_type: str
    status: str
    score: Optional[float] = None
    grade: Optional[str] = None
    findings_count: Optional[int] = None
    critical_count: Optional[int] = None
    high_count: Optional[int] = None
    medium_count: Optional[int] = None
    low_count: Optional[int] = None
    duration: Optional[int] = None
    options: Optional[dict] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    user_id: UUID

    model_config = {"from_attributes": True}


class ScanListResponse(BaseModel):
    scans: list[ScanResponse]
    total: int
    page: int
    page_size: int

    model_config = {"from_attributes": True}


class ScanSummaryResponse(BaseModel):
    total_scans: int
    critical_findings: int
    high_findings: int
    average_score: Optional[float] = None
    grade_distribution: Optional[dict] = None

    model_config = {"from_attributes": True}
