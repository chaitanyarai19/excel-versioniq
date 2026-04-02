import openpyxl
from openpyxl.styles import Font, PatternFill
import os, random, copy

OUTPUT_DIR = os.path.dirname(__file__)

BASE_DATA = {
    "Training Tracker": {
        "headers": ["Employee ID", "Name", "Course", "Status", "Completion %", "Score"],
        "rows": [
            ["E001", "Priya Sharma",   "AWS Cloud",      "Completed",   100, 88],
            ["E002", "Rahul Mehta",    "Python Basics",  "In Progress",  60, 72],
            ["E003", "Anita Desai",    "Leadership 101", "Not Started",   0,  0],
            ["E004", "Vikram Singh",   "Data Analysis",  "Completed",   100, 91],
            ["E005", "Neha Joshi",     "AWS Cloud",      "In Progress",  45, 68],
            ["E006", "Arjun Kapoor",   "Python Basics",  "Completed",   100, 85],
            ["E007", "Sunita Rao",     "Leadership 101", "In Progress",  30, 55],
            ["E008", "Deepak Kumar",   "Data Analysis",  "Not Started",   0,  0],
        ]
    },
    "Budget": {
        "headers": ["Department", "Allocated", "Spent", "Remaining", "Utilization %"],
        "rows": [
            ["Engineering",  500000, 320000, 180000, 64],
            ["HR",           120000,  89000,  31000, 74],
            ["Marketing",    250000, 198000,  52000, 79],
            ["Operations",   180000, 142000,  38000, 79],
        ]
    }
}

def make_week(week_num):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    for sheet_name, sheet_data in BASE_DATA.items():
        ws = wb.create_sheet(sheet_name)
        hdr_fill = PatternFill("solid", fgColor="4472C4")
        hdr_font = Font(color="FFFFFF", bold=True)

        for col, h in enumerate(sheet_data["headers"], 1):
            c = ws.cell(row=1, column=col, value=h)
            c.fill = hdr_fill
            c.font = hdr_font

        for row_i, row in enumerate(copy.deepcopy(sheet_data["rows"]), 2):
            if sheet_name == "Training Tracker":
                # Simulate weekly progress changes
                pct = row[4]
                if pct < 100 and week_num > 1:
                    row[4] = min(100, pct + random.randint(5, 15) * (week_num - 1))
                    if row[4] == 100:
                        row[3] = "Completed"
                        row[5] = random.randint(70, 95)
                # Add a new employee from week 4
                if week_num >= 4 and row_i == 2:
                    pass
            elif sheet_name == "Budget":
                # Simulate spending growth
                spent = row[2]
                row[2] = min(row[1], int(spent * (1 + 0.05 * week_num)))
                row[3] = row[1] - row[2]
                row[4] = round(row[2] / row[1] * 100, 1)

            for col, val in enumerate(row, 1):
                ws.cell(row=row_i, column=col, value=val)

        # Add an anomaly in week 5 — Marketing budget spike
        if sheet_name == "Budget" and week_num == 5:
            ws.cell(row=4, column=3, value=999999)
            ws.cell(row=4, column=4, value=-749999)
            ws.cell(row=4, column=5, value=400)

        # Add a new row in week 6
        if sheet_name == "Training Tracker" and week_num >= 6:
            ws.cell(row=10, column=1, value="E009")
            ws.cell(row=10, column=2, value="Kavya Nair")
            ws.cell(row=10, column=3, value="AWS Cloud")
            ws.cell(row=10, column=4, value="In Progress")
            ws.cell(row=10, column=5, value=20 * (week_num - 5))
            ws.cell(row=10, column=6, value=0)

    path = os.path.join(OUTPUT_DIR, f"week{week_num}.xlsx")
    wb.save(path)
    print(f"Created {path}")

if __name__ == "__main__":
    for w in range(1, 9):
        make_week(w)
    print("All seed files created.")