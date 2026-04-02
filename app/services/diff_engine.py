from app.models import CellDiff
from typing import Any
import openpyxl

def col_letter(n: int) -> str:
    """Convert column index (1-based) to Excel letter like A, B, AA."""
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s

def cell_ref(row: int, col: int) -> str:
    return f"{col_letter(col)}{row}"

def diff_two_dicts(data_a: dict, data_b: dict) -> list[CellDiff]:
    """Compare two parsed Excel dicts and return list of CellDiff."""
    diffs = []
    all_sheets = set(data_a.keys()) | set(data_b.keys())

    for sheet in all_sheets:
        rows_a = data_a.get(sheet, [])
        rows_b = data_b.get(sheet, [])

        max_rows = max(len(rows_a), len(rows_b))

        for ri in range(max_rows):
            row_a = rows_a[ri] if ri < len(rows_a) else []
            row_b = rows_b[ri] if ri < len(rows_b) else []
            max_cols = max(len(row_a), len(row_b))

            for ci in range(max_cols):
                val_a = row_a[ci] if ci < len(row_a) else None
                val_b = row_b[ci] if ci < len(row_b) else None

                if val_a == val_b:
                    continue

                # Determine change type
                if val_a is None and val_b is not None:
                    change_type = "added"
                elif val_a is not None and val_b is None:
                    change_type = "removed"
                else:
                    change_type = "modified"

                diffs.append(CellDiff(
                    sheet=sheet,
                    cell=cell_ref(ri + 1, ci + 1),
                    old_value=val_a,
                    new_value=val_b,
                    change_type=change_type
                ))

    return diffs