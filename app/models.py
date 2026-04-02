from pydantic import BaseModel
from typing import Any, Optional
from datetime import datetime

class HealthResponse(BaseModel):
    status: str

class VersionMeta(BaseModel):
    id: int
    filename: str
    file_key: str
    version_label: str
    uploaded_at: datetime

    class Config:
        from_attributes = True

class UploadResponse(BaseModel):
    id: int
    filename: str
    file_key: str
    version_label: str
    uploaded_at: datetime
    sheets: list[str]

class CellDiff(BaseModel):
    sheet: str
    cell: str
    old_value: Any
    new_value: Any
    change_type: str   # "modified" | "added" | "removed"

class CompareResponse(BaseModel):
    version_a_id: int
    version_b_id: int
    total_changes: int
    diffs: list[CellDiff]
    summary: str       # Gemini plain-English summary

class TimeTravelEntry(BaseModel):
    version_id: int
    version_label: str
    uploaded_at: datetime
    changes_from_previous: int

class TimeTravelResponse(BaseModel):
    file_key: str
    versions_analyzed: int
    timeline: list[TimeTravelEntry]
    narrative: str     # Gemini narration of evolution

class Insight(BaseModel):
    type: str          # "anomaly" | "trend" | "drift" | "recurring"
    sheet: str
    cell: Optional[str]
    description: str
    severity: str      # "low" | "medium" | "high"

class NumericTrend(BaseModel):
    dimension: str
    absoluteChange: float
    percentageChange: float
    description: str

class InsightsResponse(BaseModel):
    anomalies: list[Insight]
    actionableInsights: list[Insight]
    numericTrends: list[NumericTrend]

class AskResponse(BaseModel):
    answer: str
    data: Optional[Any] = None
    cannotAnswer: Optional[bool] = None

class CellEvolution(BaseModel):
    cell: str
    sheet: str
    history: list[dict]

class FormulaEvolution(BaseModel):
    cell: str
    sheet: str
    history: list[dict]

class VersionInfo(BaseModel):
    label: str
    versionDate: datetime

class AnalyseResponse(BaseModel):
    versions: list[VersionInfo]
    cellEvolutions: list[CellEvolution]
    formulaEvolutions: list[FormulaEvolution]
    snapshots: list[dict]
    answer: Optional[str] = None

class QueryResponse(BaseModel):
    question: str
    answer: str
    confidence: str    # "high" | "medium" | "low"