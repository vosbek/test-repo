from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers.health import router as health_router
from app.routers.repos import router as repos_router
from app.routers.wiki import router as wiki_router
from app.routers.chat import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB on startup
    from app.db.store import init_db
    await init_db()
    yield


app = FastAPI(
    title="DeepWiki Enterprise",
    description="Enterprise-grade codebase wiki generator",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
app.include_router(repos_router, prefix="/api")
app.include_router(wiki_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
