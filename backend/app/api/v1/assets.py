import logging
import uuid
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_active_user
from app.models.organization import Asset, Organization, OrganizationMember
from app.models.scan import Scan
from app.schemas.report import AssetResponse, AssetCreateRequest

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Assets"])


@router.get("/assets", response_model=List[AssetResponse], status_code=status.HTTP_200_OK)
def list_assets(
    asset_type: Optional[str] = Query(None),
    environment: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    org_member = db.query(OrganizationMember).filter(
        OrganizationMember.user_id == user_id
    ).first()
    if not org_member:
        return []

    query = db.query(Asset).filter(Asset.org_id == org_member.org_id)
    if asset_type:
        query = query.filter(Asset.asset_type == asset_type)
    if environment:
        query = query.filter(Asset.environment == environment)

    assets = query.order_by(Asset.last_seen.desc().nullslast()).all()
    return [
        AssetResponse(
            id=str(a.id),
            asset_type=a.asset_type,
            value=a.value,
            owner=a.owner,
            environment=a.environment,
            risk_score=a.risk_score,
            tags=a.tags,
            last_seen=a.last_seen,
            last_scan_id=a.last_scan_id,
        )
        for a in assets
    ]


@router.post("/assets", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
def create_asset(
    request: AssetCreateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    user_id = current_user.get("sub")
    org_member = db.query(OrganizationMember).filter(
        OrganizationMember.user_id == user_id
    ).first()
    if not org_member:
        raise HTTPException(status_code=403, detail="User not associated with an organization")

    existing = db.query(Asset).filter(
        Asset.org_id == org_member.org_id,
        Asset.value == request.value,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Asset already exists")

    asset = Asset(
        id=str(uuid.uuid4()),
        org_id=org_member.org_id,
        asset_type=request.asset_type,
        value=request.value,
        owner=request.owner,
        environment=request.environment,
        tags=request.tags,
        discovered_at=datetime.utcnow(),
        last_seen=datetime.utcnow(),
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)

    return AssetResponse(
        id=str(asset.id),
        asset_type=asset.asset_type,
        value=asset.value,
        owner=asset.owner,
        environment=asset.environment,
        risk_score=asset.risk_score,
        tags=asset.tags,
        last_seen=asset.last_seen,
        last_scan_id=asset.last_scan_id,
    )


@router.get("/assets/{asset_id}", response_model=AssetResponse, status_code=status.HTTP_200_OK)
def get_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    return AssetResponse(
        id=str(asset.id),
        asset_type=asset.asset_type,
        value=asset.value,
        owner=asset.owner,
        environment=asset.environment,
        risk_score=asset.risk_score,
        tags=asset.tags,
        last_seen=asset.last_seen,
        last_scan_id=asset.last_scan_id,
    )


@router.delete("/assets/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_active_user),
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    db.delete(asset)
    db.commit()
