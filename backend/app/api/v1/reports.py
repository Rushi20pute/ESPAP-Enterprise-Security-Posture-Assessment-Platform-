import logging
import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_active_user
from app.models.report import Report
from app.schemas.report import ReportGenerateRequest, ReportResponse
from app.services.report_service import ReportGenerationEngine, is_valid_pdf

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Reports"])
report_engine = ReportGenerationEngine()


@router.post("/generate", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def generate_report(
    request: ReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    scan_id_str = str(request.scan_id)
    report = report_engine.generate(
        scan_id=scan_id_str,
        report_type=request.type,
        report_format=request.format,
        db=db,
    )

    return ReportResponse(
        id=report.id,
        scan_id=report.scan_id,
        type=report.type,
        format=report.format,
        generated_at=report.generated_at,
        filename=report.download_filename,
    )


@router.get("", status_code=status.HTTP_200_OK)
def list_reports(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    reports = (
        db.query(Report)
        .filter(Report.created_by == user_id)
        .order_by(Report.generated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    total = db.query(Report).filter(Report.created_by == user_id).count()

    return {
        "reports": [
            ReportResponse(
                id=r.id,
                scan_id=r.scan_id,
                type=r.type,
                format=r.format,
                generated_at=r.generated_at,
                filename=r.download_filename,
            )
            for r in reports
        ],
        "total": total,
        "page": (skip // limit) + 1 if limit > 0 else 1,
        "page_size": limit,
    }


@router.get("/{report_id}", response_model=ReportResponse, status_code=status.HTTP_200_OK)
def get_report(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found",
        )

    return ReportResponse(
        id=report.id,
        scan_id=report.scan_id,
        type=report.type,
        format=report.format,
        generated_at=report.generated_at,
        filename=report.download_filename,
    )


@router.get("/{report_id}/download", status_code=status.HTTP_200_OK)
def download_report(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found",
        )
    if not report.file_path or not os.path.exists(report.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report file not found on disk",
        )

    if report.format == "pdf" and not is_valid_pdf(report.file_path):
        logger.warning(f"Attempted download of corrupted PDF: {report.file_path}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Report file is corrupted or invalid",
        )

    media_type = "application/octet-stream"
    if report.format == "html":
        media_type = "text/html"
    elif report.format == "json":
        media_type = "application/json"
    elif report.format == "pdf":
        media_type = "application/pdf"

    download_name = report.download_filename or os.path.basename(report.file_path)
    if not download_name.endswith(f".{report.format}"):
        download_name = f"{download_name}.{report.format}"

    return FileResponse(
        path=report.file_path,
        media_type=media_type,
        filename=download_name,
    )


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found",
        )

    if report.file_path and os.path.exists(report.file_path):
        try:
            os.remove(report.file_path)
        except OSError:
            logger.warning(f"Failed to delete report file: {report.file_path}")

    db.delete(report)
    db.commit()
