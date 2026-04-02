from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.database import get_db, ExcelVersion
from app.models import TimeTravelResponse, TimeTravelEntry
from app.services.excel_parser import json_to_dict
from app.services.diff_engine import diff_two_dicts
from app.services.gemini_service import narrate_time_travel

router = APIRouter()

class TimeTravelRequest(BaseModel):
    file_key: str
    from_label: Optional[str] = None   # e.g. "week1"
    to_label: Optional[str]   = None   # e.g. "week8"

@router.post("/time-travel", response_model=TimeTravelResponse)
async def time_travel(req: TimeTravelRequest, db: AsyncSession = Depends(get_db)):
    q = select(ExcelVersion)\
        .where(ExcelVersion.file_key == req.file_key)\
        .order_by(ExcelVersion.uploaded_at)
    result = await db.execute(q)
    versions = result.scalars().all()

    if not versions:
        raise HTTPException(status_code=404, detail=f"No versions for key '{req.file_key}'")

    # Filter by label range if provided
    if req.from_label:
        versions = [v for v in versions if v.version_label >= req.from_label]
    if req.to_label:
        versions = [v for v in versions if v.version_label <= req.to_label]

    if len(versions) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 versions to time-travel")

    timeline = []
    timeline_text_parts = []

    for i, v in enumerate(versions):
        changes = 0
        if i > 0:
            prev = versions[i - 1]
            diffs = diff_two_dicts(
                json_to_dict(prev.data_json),
                json_to_dict(v.data_json)
            )
            changes = len(diffs)
            timeline_text_parts.append(
                f"{prev.version_label} → {v.version_label}: {changes} changes"
            )

        timeline.append(TimeTravelEntry(
            version_id             = v.id,
            version_label          = v.version_label,
            uploaded_at            = v.uploaded_at,
            changes_from_previous  = changes
        ))

    narrative = narrate_time_travel("\n".join(timeline_text_parts), req.file_key)

    return TimeTravelResponse(
        file_key           = req.file_key,
        versions_analyzed  = len(versions),
        timeline           = timeline,
        narrative          = narrative
    )