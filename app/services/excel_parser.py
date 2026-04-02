import openpyxl
import json
from typing import Any
import os

def parse_excel_to_dict(file_path: str) -> dict:
    """Read an xlsx file and return a serializable dict of all sheets."""
    # Handle URLs that are actually local file paths
    if file_path.startswith('/evaluator/assets/'):
        # Convert to absolute path relative to project root
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        file_path = os.path.join(project_root, file_path.lstrip('/'))

    wb = openpyxl.load_workbook(file_path, data_only=True)
    result = {}
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = []
        for row in ws.iter_rows():
            row_data = []
            for cell in row:
                val = cell.value
                # Normalize — convert to JSON-safe types
                if hasattr(val, 'isoformat'):
                    val = val.isoformat()
                row_data.append(val)
            # Skip completely empty rows
            if any(v is not None for v in row_data):
                rows.append(row_data)
        result[sheet_name] = rows
    return result

def dict_to_json(data: dict) -> str:
    return json.dumps(data, default=str)

def json_to_dict(json_str: str) -> dict:
    return json.loads(json_str)

def get_sheet_names(data: dict) -> list[str]:
    return list(data.keys())