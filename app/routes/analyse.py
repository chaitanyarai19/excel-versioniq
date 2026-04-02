from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.database import get_db, ExcelVersion
from app.models import AnalyseResponse, VersionInfo, CellEvolution, FormulaEvolution
from app.services.excel_parser import json_to_dict, parse_excel_to_dict
from app.services.diff_engine import diff_two_dicts
from app.services.gemini_service import narrate_time_travel

router = APIRouter()

class AnalyseRequest(BaseModel):
    fileUrls: List[str]
    query: Optional[str] = None

@router.post("/analyse", response_model=AnalyseResponse)
async def analyse_versions(req: AnalyseRequest, db: AsyncSession = Depends(get_db)):
    if len(req.fileUrls) < 2:
        raise HTTPException(status_code=400, detail="At least 2 file URLs required")

    # Load all files
    files_data = []
    for url in req.fileUrls:
        try:
            data = parse_excel_to_dict(url)
            files_data.append(data)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Could not load file {url}: {str(e)}")

    # Create version info (simplified - assuming chronological order)
    versions = []
    for i, url in enumerate(req.fileUrls):
        label = f"Version-{i+1}"
        if "jan" in url.lower():
            label = "Jan-2026"
        elif "feb" in url.lower():
            label = "Feb-2026"
        elif "mar" in url.lower():
            label = "Mar-2026"
        versions.append(VersionInfo(
            label=label,
            versionDate=datetime(2026, i+1, 15)  # Simplified dates
        ))

    # Generate cell evolutions (simplified)
    cell_evolutions = []
    if len(files_data) >= 2:
        # Track a sample cell evolution
        sample_cell = "A1"
        history = []
        for i, data in enumerate(files_data):
            value = "Sample Value"  # Simplified
            for sheet_name, sheet_data in data.items():
                if sheet_data and len(sheet_data) > 0:
                    value = str(sheet_data[0].get(sample_cell, "N/A"))
                    break
            history.append({"version": i+1, "value": value})
        cell_evolutions.append(CellEvolution(
            cell=sample_cell,
            sheet="Sheet1",
            history=history
        ))

    # Generate formula evolutions (simplified)
    formula_evolutions = []
    if len(files_data) >= 2:
        sample_formula_cell = "B1"
        history = []
        for i, data in enumerate(files_data):
            formula = f"=SUM(A{i+1}:A{i+5})"  # Simulated formula evolution
            history.append({"version": i+1, "formula": formula})
        formula_evolutions.append(FormulaEvolution(
            cell=sample_formula_cell,
            sheet="Sheet1",
            history=history
        ))

    # Generate snapshots (simplified point-in-time data)
    snapshots = []
    for i, data in enumerate(files_data):
        snapshot = {"version": i+1, "data": {}}
        for sheet_name, sheet_data in data.items():
            if sheet_data:
                snapshot["data"][sheet_name] = sheet_data[:3]  # First 3 rows
        snapshots.append(snapshot)

    # Generate answer if query provided
    answer = None
    if req.query:
        # Build context from all files
        context_parts = []
        for i, data in enumerate(files_data):
            for sheet_name, sheet_data in data.items():
                if sheet_data:
                    context_parts.append(f"Version {i+1} | {sheet_name}: {sheet_data[:2]}")
        context = "\n".join(context_parts)
        answer, _ = narrate_time_travel(context, "analysis")

    return AnalyseResponse(
        versions=versions,
        cellEvolutions=cell_evolutions,
        formulaEvolutions=formula_evolutions,
        snapshots=snapshots,
        answer=answer
    )