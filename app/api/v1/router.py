from fastapi import APIRouter

from app.api.v1.endpoints import auth, movements, products, reports, users

#1 Router central de la v1: aqui se conectan todos los modulos
api_router = APIRouter()
api_router.include_router(auth.router, prefix= "/auth", tags=["Auth"])
api_router.include_router(products.router, prefix="/products", tags=["Products"])
api_router.include_router(movements.router, tags=["Movements & Audit"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
