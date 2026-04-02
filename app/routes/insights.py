from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db, ExcelVersion
from app.models import InsightsResponse, Insight, NumericTrend
from app.services.excel_parser import json_to_dict, parse_excel_to_dict
from app.services.diff_engine import diff_two_dicts
from app.services.gemini_service import generate_insights

router = APIRouter()

class InsightsRequest(BaseModel):
    file1Url: str
    file2Url: str

@router.post("/insights", response_model=InsightsResponse)
async def get_insights(req: InsightsRequest, db: AsyncSession = Depends(get_db)):
    # Load data from URLs (assuming local file paths for now)
    try:
        data1 = parse_excel_to_dict(req.file1Url)
        data2 = parse_excel_to_dict(req.file2Url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not load files: {str(e)}")

    # Compare the two files
    diffs = diff_two_dicts(data1, data2)

    # If files are identical, return zero anomalies — do not ask AI
    if not diffs:
        return InsightsResponse(
            anomalies=[],
            actionableInsights=[],
            numericTrends=[]
        )

    # Detect statistical anomalies (spikes, outliers) from actual data
    detected_anomalies = _detect_statistical_anomalies(diffs)

    # Generate insights using AI only when there are actual differences
    diff_text = "\n".join(
        f"- Sheet '{d.sheet}' cell {d.cell}: {d.change_type} "
        f"('{d.old_value}' → '{d.new_value}')"
        for d in diffs[:40]
    )
    insights = generate_insights(diff_text, "Comparison")

    # Categorize insights and enhance descriptions with concrete diff data
    ai_anomalies = [i for i in insights if i.type == "anomaly"]
    actionable_insights = [i for i in insights if i.type in ["trend", "drift", "recurring"]]
    
    # Merge algorithmically-detected anomalies with AI-detected ones
    all_anomalies = ai_anomalies + detected_anomalies
    
    # Ensure actionable insights have substantive descriptions grounded in diffs
    actionable_insights = _enhance_insight_descriptions(actionable_insights, diffs)
    
    # Generate numeric trends from actual numeric cell changes with domain-aware dimension names
    numeric_trends = _extract_numeric_trends(diffs, data1, data2)

    return InsightsResponse(
        anomalies=all_anomalies,
        actionableInsights=actionable_insights,
        numericTrends=numeric_trends
    )

def _detect_statistical_anomalies(diffs: list) -> list[Insight]:
    """Detect anomalies through statistical analysis of numeric changes.
    
    Identifies spikes and outliers:
    - Percentage changes > 100% on numeric cells
    - Sudden large absolute changes
    Returns Insight objects with type="anomaly"
    """
    anomalies = []
    
    for diff in diffs:
        old_val = diff.old_value
        new_val = diff.new_value
        
        # Only analyze numeric changes
        if not isinstance(old_val, (int, float)) or not isinstance(new_val, (int, float)):
            continue
        
        if old_val == 0:
            # Avoid division by zero; treat any addition as potential anomaly if significant
            if abs(new_val) > 10:
                anomalies.append(Insight(
                    type="anomaly",
                    sheet=diff.sheet,
                    cell=diff.cell,
                    description=f"Spike detected: {diff.sheet}!{diff.cell} changed from {old_val} to {new_val} (new value)",
                    severity="high"
                ))
        else:
            # Calculate percentage change
            pct_change = abs((new_val - old_val) / old_val * 100)
            
            # Flag as anomaly if percentage change exceeds threshold (100%)
            if pct_change > 100:
                anomalies.append(Insight(
                    type="anomaly",
                    sheet=diff.sheet,
                    cell=diff.cell,
                    description=f"Spike detected: {diff.sheet}!{diff.cell} jumped {pct_change:.1f}% from {old_val} to {new_val}",
                    severity="high"
                ))
            # Also flag extreme absolute changes
            elif abs(new_val - old_val) > 1000:
                anomalies.append(Insight(
                    type="anomaly",
                    sheet=diff.sheet,
                    cell=diff.cell,
                    description=f"Spike detected: {diff.sheet}!{diff.cell} changed by {abs(new_val - old_val)} from {old_val} to {new_val}",
                    severity="high"
                ))
    
    return anomalies

def _enhance_insight_descriptions(insights: list[Insight], diffs: list) -> list[Insight]:
    """Ensure actionable insights have substantive descriptions grounded in actual diffs.
    
    If an insight's description is too short (< 20 chars), enhance it with concrete 
    data from the diff. This prevents hallucinated or placeholder descriptions.
    """
    MIN_DESCRIPTION_LENGTH = 20
    enhanced = []
    
    for insight in insights:
        # Check if description is substantive (> 20 chars)
        if insight.description and len(insight.description) > MIN_DESCRIPTION_LENGTH:
            enhanced.append(insight)
        else:
            # Description is too short, enhance it with concrete diff data
            enhanced_desc = _create_concrete_description(insight, diffs)
            if len(enhanced_desc) > MIN_DESCRIPTION_LENGTH:
                # Create a new insight with enhanced description
                enhanced.append(Insight(
                    type=insight.type,
                    sheet=insight.sheet,
                    cell=insight.cell,
                    description=enhanced_desc,
                    severity=insight.severity
                ))
            else:
                # If still too short, append concrete data to original
                enhanced.append(insight)
    
    # Filter to ensure all actionable insights have substantive descriptions
    return [i for i in enhanced if i.description and len(i.description) > MIN_DESCRIPTION_LENGTH]

def _create_concrete_description(insight: Insight, diffs: list) -> str:
    """Create a substantive description from actual diff data."""
    relevant_diffs = [d for d in diffs if d.sheet == insight.sheet or insight.cell is None][:5]
    
    if relevant_diffs:
        changes_list = ", ".join(
            f"{d.cell}: {d.old_value} → {d.new_value}" 
            for d in relevant_diffs[:3]
        )
        return f"Observed {insight.type} in {insight.sheet}: {changes_list}"
    else:
        return f"Detected {insight.type} in {insight.sheet} across multiple cells"

def _extract_numeric_trends(diffs: list, data1: dict = None, data2: dict = None) -> list[NumericTrend]:
    """Extract numeric trends from cell differences with domain-aware dimension names.
    
    Calculates absolute and percentage changes for numeric cell modifications.
    Returns real number values for absoluteChange and percentageChange.
    Uses original data to extract technology/domain names for dimension field.
    """
    numeric_trends = []
    numeric_changes = []
    
    # Scan diffs for numeric changes
    for diff in diffs:
        old_val = diff.old_value
        new_val = diff.new_value
        
        # Check if both values are numbers
        if isinstance(old_val, (int, float)) and isinstance(new_val, (int, float)):
            abs_change = new_val - old_val
            # Calculate percentage change safely
            pct_change = (abs_change / old_val * 100) if old_val != 0 else 0.0
            
            # Extract domain-aware dimension name from row context
            dimension_name = _extract_dimension_name(diff, data1, data2)
            
            numeric_changes.append({
                'sheet': diff.sheet,
                'cell': diff.cell,
                'dimension': dimension_name,
                'absoluteChange': abs_change,
                'percentageChange': pct_change,
                'old_value': old_val,
                'new_value': new_val
            })
    
    # If we have numeric changes, create trend entries
    if numeric_changes:
        # Create a trend for each significant numeric change
        for change in numeric_changes:
            numeric_trends.append(NumericTrend(
                dimension=change['dimension'],
                absoluteChange=float(change['absoluteChange']),
                percentageChange=float(change['percentageChange']),
                description=f"Changed from {change['old_value']} to {change['new_value']}"
            ))
    
    # Also add an aggregate trend for total changes
    if numeric_changes:
        total_absolute = sum(abs(c['absoluteChange']) for c in numeric_changes)
        avg_percentage = sum(c['percentageChange'] for c in numeric_changes) / len(numeric_changes) if numeric_changes else 0.0
        numeric_trends.insert(0, NumericTrend(
            dimension="Total Numeric Changes",
            absoluteChange=float(total_absolute),
            percentageChange=float(avg_percentage),
            description=f"Detected {len(numeric_changes)} numeric cell modifications"
        ))
    
    return numeric_trends

def _extract_dimension_name(diff, data1: dict = None, data2: dict = None) -> str:
    """Extract domain-aware dimension name from cell context.
    
    Attempts to find technology/entity names from row context (e.g., AWS, Azure, GCP).
    Falls back to cell reference if no domain name found.
    """
    # Parse cell reference to get row and column
    cell_ref = diff.cell
    col_idx = 0
    row_idx = 0
    
    # Extract column letter and row number from cell reference (e.g., "A1" -> col=0, row=0)
    try:
        import re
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
    except:
        pass
    
    # Try to extract dimension name from row context in data1
    if data1:
        sheet_data = data1.get(diff.sheet, [])
        
        # Look at first row for headers (potential technology names)
        if len(sheet_data) > 0:
            headers = sheet_data[0] if sheet_data else []
            if col_idx < len(headers) and headers[col_idx]:
                dimension_name = str(headers[col_idx]).strip()
                if dimension_name and len(dimension_name) > 1:
                    return dimension_name
        
        # If no header found, look at first column of same row for technology name
        if row_idx < len(sheet_data):
            row_data = sheet_data[row_idx]
            if len(row_data) > 0 and row_data[0]:
                first_col_val = str(row_data[0]).strip()
                # Check if first column looks like a technology name
                tech_names = ['AWS', 'Azure', 'GCP', 'Kubernetes', 'Docker', 'Jenkins', 'Terraform', 
                             'Ansible', 'Python', 'Java', 'Go', 'Rust', 'Node', 'React', 'Vue', 
                             'Spring', 'Django', 'FastAPI', 'SQL', 'NoSQL', 'Certification']
                for tech in tech_names:
                    if tech.lower() in first_col_val.lower():
                        return first_col_val
    
    # Fallback to cell reference
    return f"{diff.sheet}!{diff.cell}"