from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker

from vimeo_backend.catalog.router import admin_router as catalog_admin_router
from vimeo_backend.catalog.router import public_router as catalog_public_router
from vimeo_backend.core.config import get_settings
from vimeo_backend.db.session import SessionDep, create_engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    engine = create_engine(get_settings())
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    yield
    await engine.dispose()


app = FastAPI(title="Vimeo Backend", lifespan=lifespan)

app.include_router(catalog_public_router)
app.include_router(catalog_admin_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
async def health_db(session: SessionDep) -> dict[str, str]:
    await session.execute(text("select 1"))
    return {"status": "ok"}
