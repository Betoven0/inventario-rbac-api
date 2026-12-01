from fastapi import APIRouter

from app.api.v1.endpoints import auth

#1 Router central de la v1: aqui se conectan todos los modulos
api_router = APIRouter()
api_router.include_router(auth.router, prefix= "/auth", tags=["Auth"])