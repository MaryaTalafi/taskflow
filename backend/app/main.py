import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import engine, Base
from app.core.redis_client import redis_pubsub
from app.routers import all_routers

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables if not present (helpful for dev/sqlite fallback)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Initialize uploads folder
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # Initialize Redis connection with fallback
    await redis_pubsub.init_redis()

    yield

    # Shutdown logic if needed
    if redis_pubsub.redis_client:
        await redis_pubsub.redis_client.close()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for file uploads
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Include Routers
for router in all_routers:
    app.include_router(router)

@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "ok",
        "app": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "redis_connected": redis_pubsub.is_connected
    }
