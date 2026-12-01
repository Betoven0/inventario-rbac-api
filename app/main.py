from contextlib import asynccontextmanager

from fastapi import FastAPI

import app.models  # noqa: F401  (registra las tablas en Base.metadata)
from app.api.v1.router import api_router
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine


#1 Ciclo de vida: crea tablas al arrancar y cierra conexiones al apagar 
@asynccontextmanager
async def lifespan(app:FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()
    

app = FastAPI(
    title = settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan = lifespan,
)

app.include_router(api_router, prefix = settings.API_V1_STR)


#2 Health check (lo usanlos servidores de despliegue para saber si la API vive)

@app.get("/health", tags = ["Health"])
async def health() -> dict[str, str]:
    return{"status":"ok"} 
