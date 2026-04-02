from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db, ExcelVersion
from app.models import VersionMeta
from typing import Optional

router = APIRouter()

@router.get("/versions", response_model=list[VersionMeta])
async def list_versions(
    file_key: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    q = select(ExcelVersion).order_by(ExcelVersion.uploaded_at)
    if file_key:
        q = q.where(ExcelVersion.file_key == file_key)
    result = await db.execute(q)
    return result.scalars().all()

@router.get("/versions/{version_id}", response_model=VersionMeta)
async def get_version(version_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ExcelVersion).where(ExcelVersion.id == version_id)
    )
    v = result.scalars().first()
    if not v:
        raise HTTPException(status_code=404, detail="Version not found")
    return v