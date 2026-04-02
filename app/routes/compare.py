from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db, ExcelVersion
from app.models import CompareResponse
from app.services.excel_parser import json_to_dict
from app.services.diff_engine import diff_two_dicts
from app.services.gemini_service import summarize_diff

router = APIRouter()

class CompareRequest(BaseModel):
    version_a_id: int
    version_b_id: int

@router.post("/compare", response_model=CompareResponse)
async def compare_versions(req: CompareRequest, db: AsyncSession = Depends(get_db)):
    async def fetch(vid):
        r = await db.execute(select(ExcelVersion).where(ExcelVersion.id == vid))
        v = r.scalars().first()
        if not v:
            raise HTTPException(status_code=404, detail=f"Version {vid} not found")
        return v

    va = await fetch(req.version_a_id)
    vb = await fetch(req.version_b_id)

    data_a = json_to_dict(va.data_json)
    data_b = json_to_dict(vb.data_json)
    diffs  = diff_two_dicts(data_a, data_b)

    summary = summarize_diff(diffs, va.version_label, vb.version_label)

    return CompareResponse(
        version_a_id   = va.id,
        version_b_id   = vb.id,
        total_changes  = len(diffs),
        diffs          = diffs,
        summary        = summary
    )