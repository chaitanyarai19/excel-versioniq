import os, glob
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import ExcelVersion, AsyncSessionLocal
from app.services.excel_parser import parse_excel_to_dict, dict_to_json

SEED_DIR = os.path.join(os.path.dirname(__file__), "..", "seed_data")

async def run_seed():
    """Load all seed xlsx files into the DB if not already seeded."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(ExcelVersion).limit(1))
        if result.scalars().first():
            print("Seed data already loaded, skipping.")
            return

        pattern = os.path.join(SEED_DIR, "week*.xlsx")
        files = sorted(glob.glob(pattern))

        if not files:
            print(f"WARNING: No seed files found at {SEED_DIR}")
            return

        for fpath in files:
            fname = os.path.basename(fpath)
            label = fname.replace(".xlsx", "")          # e.g. "week1"
            data  = parse_excel_to_dict(fpath)
            sheets = list(data.keys())

            version = ExcelVersion(
                filename      = fname,
                file_key      = "tracker",
                version_label = label,
                data_json     = dict_to_json(data),
                file_path     = fpath
            )
            session.add(version)
            print(f"Seeded: {fname} ({len(sheets)} sheets)")

        await session.commit()
        print(f"Seed complete: {len(files)} versions loaded.")