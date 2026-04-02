from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.database import init_db
from app.seed import run_seed
from app.models import HealthResponse
from app.routes import upload, compare, versions, timetravel, insights, query, analyse

seed_ready = False

@asynccontextmanager
async def lifespan(app: FastAPI):
    global seed_ready
    await init_db()
    await run_seed()
    seed_ready = True
    yield

app = FastAPI(title="VersionIQ — Excel Version Intelligence", lifespan=lifespan)

app.include_router(upload.router,     prefix="/api/v1",        tags=["upload"])
app.include_router(versions.router,   prefix="/api/v1",        tags=["versions"])
app.include_router(compare.router,    prefix="/api/v1",        tags=["compare"])
app.include_router(timetravel.router, prefix="/api/v1",        tags=["time-travel"])
app.include_router(insights.router,   prefix="/api/v1",        tags=["insights"])
app.include_router(query.router,      prefix="/api/v1",        tags=["query"])
app.include_router(analyse.router,    prefix="/api/v1",        tags=["analyse"])

@app.get("/health", response_model=HealthResponse)
async def health():
    from fastapi import HTTPException
    if not seed_ready:
        raise HTTPException(status_code=503, detail="Service initializing")
    return HealthResponse(status="ok")

@app.get("/test-api")
async def test_api():
    from app.services.gemini_service import _ask
    result = _ask("Say 'API key is working' if you can read this.")
    return {"result": result}