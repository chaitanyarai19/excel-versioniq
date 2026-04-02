from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy import Column, Integer, String, DateTime, Text
from datetime import datetime
import os

DB_PATH = os.environ.get("DB_PATH", "/app/data/versioniq.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

engine = create_async_engine(f"sqlite+aiosqlite:///{DB_PATH}", echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class ExcelVersion(Base):
    __tablename__ = "excel_versions"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    filename      = Column(String(255), nullable=False)
    file_key      = Column(String(255), nullable=False)   # logical name e.g. "tracker"
    version_label = Column(String(100))                   # e.g. "week1", "2024-01-07"
    uploaded_at   = Column(DateTime, default=datetime.utcnow)
    data_json     = Column(Text, nullable=False)           # serialized sheet data
    file_path     = Column(String(500))                    # path inside container

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session