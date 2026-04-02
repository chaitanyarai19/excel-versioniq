from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db, ExcelVersion
from app.models import AskResponse
from app.services.excel_parser import json_to_dict, parse_excel_to_dict
from app.services.diff_engine import diff_two_dicts
from app.services.gemini_service import answer_query

router = APIRouter()

class AskRequest(BaseModel):
    file1Url: str
    file2Url: str
    query: str

@router.post("/ask", response_model=AskResponse)
async def ask_intelligence(req: AskRequest, db: AsyncSession = Depends(get_db)):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    # Load data from URLs
    try:
        data1 = parse_excel_to_dict(req.file1Url)
        data2 = parse_excel_to_dict(req.file2Url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not load files: {str(e)}")

    # Compare the two files
    diffs = diff_two_dicts(data1, data2)

    # Build rich context from diffs or explicitly state no changes
    if not diffs:
        # Explicitly state no changes to ensure different answer
        context = "DATASET COMPARISON RESULT: No changes detected. The two files are identical — every cell value matches."
        numeric_summary = None
        tech_metrics = None
    else:
        # Build detailed context from actual changes
        context_parts = [
            f"DATASET COMPARISON RESULT: Found {len(diffs)} changes between files.",
            "",
            "Changes detected:"
        ]
        for diff in diffs[:20]:  # limit for token efficiency
            context_parts.append(f"- {diff.sheet}!{diff.cell}: {diff.change_type} from '{diff.old_value}' to '{diff.new_value}'")
        
        if len(diffs) > 20:
            context_parts.append(f"... and {len(diffs) - 20} more changes")
        
        context = "\n".join(context_parts)
        
        # Extract numeric summary for count-type questions
        numeric_summary = _extract_numeric_summary(diffs)
        
        # Extract technology metrics early so AI can reference them
        tech_metrics = _extract_technology_metrics(diffs, data1, data2)

    # Get answer from AI, passing technology metrics for context
    answer, confidence = answer_query(req.query, context, numeric_summary, tech_metrics)

    # Determine if we can answer
    cannot_answer = confidence == "low" or "cannot" in answer.lower()

    # Prepare structured evidence data to back the answer
    evidence_data = None
    if diffs and len(diffs) > 0:
        # Use already-extracted technology metrics
        evidence_data = {
            "totalChanges": len(diffs),
            "sampleChanges": diffs[:5],
            "technologyMetrics": tech_metrics,  # Use pre-extracted metrics
            "summary": {
                "totalAdditions": numeric_summary.get("additions", 0) if numeric_summary else 0,
                "totalModifications": numeric_summary.get("modifications", 0) if numeric_summary else 0,
                "totalRemovals": numeric_summary.get("removals", 0) if numeric_summary else 0,
            }
        }

    return AskResponse(
        answer=answer,
        data=evidence_data,
        cannotAnswer=cannot_answer
    )

def _extract_numeric_summary(diffs: list) -> dict:
    """Extract numeric insights from diffs for count-type queries.
    
    Returns summary of:
    - Total number of changes
    - Number of additions, modifications, removals
    - Min/max/avg numeric changes
    """
    summary = {
        "totalChanges": len(diffs),
        "additions": len([d for d in diffs if d.change_type == "added"]),
        "modifications": len([d for d in diffs if d.change_type == "modified"]),
        "removals": len([d for d in diffs if d.change_type == "removed"]),
    }
    
    # Calculate numeric shift statistics
    numeric_diffs = []
    for diff in diffs:
        if isinstance(diff.old_value, (int, float)) and isinstance(diff.new_value, (int, float)):
            numeric_diffs.append({"old": diff.old_value, "new": diff.new_value})
    
    if numeric_diffs:
        changes = [d["new"] - d["old"] for d in numeric_diffs]
        summary["numericChanges"] = len(numeric_diffs)
        summary["totalNumericShift"] = sum(changes)
        summary["avgNumericChange"] = sum(changes) / len(changes) if changes else 0
    
    return summary

def _extract_technology_metrics(diffs: list, data1: dict = None, data2: dict = None) -> list:
    """Extract technology-level metrics from diffs for structured evidence.
    
    Aggregates changes by technology (extracted from row labels) to provide
    structured evidence backing natural language claims.
    
    Returns list of technology metrics with old/new values and growth %.
    """
    tech_data = {}
    
    for diff in diffs:
        # Extract technology name from cell context
        tech_name = _extract_tech_name_from_diff(diff, data1, data2)
        
        if tech_name not in tech_data:
            tech_data[tech_name] = {
                "technology": tech_name,
                "changes": [],
                "changeCount": 0,
            }
        
        tech_data[tech_name]["changes"].append({
            "cell": diff.cell,
            "sheet": diff.sheet,
            "old_value": diff.old_value,
            "new_value": diff.new_value,
            "change_type": diff.change_type
        })
        tech_data[tech_name]["changeCount"] += 1
    
    # Calculate growth metrics for each technology
    metrics = []
    for tech, data in tech_data.items():
        # Extract numeric growth if available
        numeric_changes = [c for c in data["changes"] 
                          if isinstance(c["old_value"], (int, float)) and isinstance(c["new_value"], (int, float))]
        
        metric = {
            "technology": tech,
            "changeCount": data["changeCount"],
            "changes": data["changes"][:3]  # Limit to 3 samples
        }
        
        if numeric_changes:
            total_growth = sum(c["new_value"] - c["old_value"] for c in numeric_changes)
            total_old = sum(c["old_value"] for c in numeric_changes)
            if total_old != 0:
                growth_pct = (total_growth / total_old * 100)
            else:
                growth_pct = 0
            
            metric["numericGrowth"] = total_growth
            metric["growthPercentage"] = round(growth_pct, 1)
            metric["sampleValues"] = [{
                "cell": c["cell"],
                "old": c["old_value"],
                "new": c["new_value"],
                "change": c["new_value"] - c["old_value"]
            } for c in numeric_changes[:2]]
        
        metrics.append(metric)
    
    # Sort by change count (descending) to highlight most-changed technologies
    metrics.sort(key=lambda x: x.get("growthPercentage", x["changeCount"]), reverse=True)
    
    return metrics[:10]  # Return top 10 technologies

def _extract_tech_name_from_diff(diff, data1: dict = None, data2: dict = None) -> str:
    """Extract technology name from diff context."""
    import re
    
    cell_ref = diff.cell
    try:
        match = re.match(r'([A-Z]+)(\d+)', cell_ref)
        if match:
            col_letters = match.group(1)
            row_num = int(match.group(2))
            
            # Convert column letters to 0-based index
            col_idx = 0
            for char in col_letters:
                col_idx = col_idx * 26 + (ord(char) - ord('A') + 1)
            col_idx -= 1
            row_idx = row_num - 1
            
            # Try to get technology name from first column of same row
            if data1:
                sheet_data = data1.get(diff.sheet, [])
                if row_idx < len(sheet_data) and len(sheet_data[row_idx]) > 0:
                    first_col = str(sheet_data[row_idx][0]).strip()
                    if first_col and len(first_col) > 1:
                        return first_col
    except:
        pass
    
    # Fallback to generic naming
    return f"Row {diff.cell}"