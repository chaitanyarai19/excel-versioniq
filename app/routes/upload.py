from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db, ExcelVersion
from app.models import UploadResponse
from app.services.excel_parser import parse_excel_to_dict, dict_to_json, get_sheet_names
import shutil, os, tempfile
from datetime import datetime

router = APIRouter()

@router.post("/upload", response_model=UploadResponse)
async def upload_excel(
    file: UploadFile = File(...),
    file_key: str = Form("tracker"),
    version_label: str = Form(""),
    db: AsyncSession = Depends(get_db)
):
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx files are supported")

    # Save temporarily to parse
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        data  = parse_excel_to_dict(tmp_path)
        sheets = get_sheet_names(data)
        label  = version_label or datetime.utcnow().strftime("%Y-%m-%d_%H:%M")

        version = ExcelVersion(
            filename      = file.filename,
            file_key      = file_key,
            version_label = label,
            data_json     = dict_to_json(data),
            file_path     = tmp_path,
            uploaded_at   = datetime.utcnow()
        )
        db.add(version)
        await db.commit()
        await db.refresh(version)

        return UploadResponse(
            id            = version.id,
            filename      = version.filename,
            file_key      = version.file_key,
            version_label = version.version_label,
            uploaded_at   = version.uploaded_at,
            sheets        = sheets
        )
    except Exception as e:
        os.unlink(tmp_path)
        raise HTTPException(status_code=500, detail=str(e))