from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401  (registra las tablas en Base.metadata)
from app.api.v1.router import api_router
from app.core.config import settings
from app.db.base import Base
from app.db.init_db import create_demo_products, create_demo_users, create_first_admin
from app.db.session import AsyncSessionLocal, engine


#1 Ciclo de vida: crea tablas al arrancar y cierra conexiones al apagar 
@asynccontextmanager
async def lifespan(app:FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await create_first_admin(db)
        if settings.DEMO_MODE:
            await create_demo_users(db)
            await create_demo_products(db)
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

#3 CORS: permite que el frontend (otro dominio/puerto) llame a la API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)