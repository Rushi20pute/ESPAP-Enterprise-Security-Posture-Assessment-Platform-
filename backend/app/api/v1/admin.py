import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.middleware.auth import get_current_user, require_role
from app.models.scan import Scan, ScanResult, ScanFinding
from app.models.user import User
from app.schemas.user import UserResponse, UserListResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Admin"])

admin_required = require_role("admin")


class RoleUpdateRequest(BaseModel):
    role: str


@router.get("/users", response_model=UserListResponse, status_code=status.HTTP_200_OK)
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: dict = Depends(admin_required),
):
    users = db.query(User).offset(skip).limit(limit).all()
    total = db.query(func.count(User.id)).scalar()

    return UserListResponse(
        users=users,
        total=total,
    )


@router.put("/users/{user_id}/role", status_code=status.HTTP_200_OK)
def update_user_role(
    user_id: str,
    request: RoleUpdateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(admin_required),
):
    if request.role not in ("admin", "analyst", "viewer"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role must be one of: admin, analyst, viewer",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user.role = request.role
    db.commit()
    db.refresh(user)

    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        company=user.company,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
        last_login=user.last_login,
    )


@router.put("/users/{user_id}/deactivate", status_code=status.HTTP_200_OK)
def deactivate_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(admin_required),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    admin_id = current_user.get("sub")
    if str(user.id) == admin_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate yourself",
        )

    user.is_active = False
    db.commit()
    db.refresh(user)

    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        company=user.company,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
        last_login=user.last_login,
    )


@router.get("/stats", status_code=status.HTTP_200_OK)
def get_system_stats(
    db: Session = Depends(get_db),
    current_user: dict = Depends(admin_required),
):
    total_users = db.query(func.count(User.id)).scalar()
    active_users = db.query(func.count(User.id)).filter(User.is_active.is_(True)).scalar()
    total_scans = db.query(func.count(Scan.id)).scalar()
    completed_scans = db.query(func.count(Scan.id)).filter(Scan.status == "completed").scalar()
    failed_scans = db.query(func.count(Scan.id)).filter(Scan.status == "failed").scalar()
    total_findings = db.query(func.count(ScanFinding.id)).scalar()

    critical_findings = (
        db.query(func.count(ScanFinding.id))
        .filter(ScanFinding.severity == "CRITICAL")
        .scalar()
    )
    high_findings = (
        db.query(func.count(ScanFinding.id))
        .filter(ScanFinding.severity == "HIGH")
        .scalar()
    )

    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_scans": total_scans,
        "completed_scans": completed_scans,
        "failed_scans": failed_scans,
        "total_findings": total_findings,
        "critical_findings": critical_findings,
        "high_findings": high_findings,
    }
