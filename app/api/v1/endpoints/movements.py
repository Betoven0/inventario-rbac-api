from datetime import date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import require_permission
from app.core.permissions import Permission, has_permission
from app.db.session import get_db
from app.models.audit import AuditLog, MovementType
from app.models.product import Product
from app.models.user import User
from app.schemas.audit import (
    AuditLogDetailResponse,
    AuditLogResponse,
    StockMovementCreate,
)
from app.schemas.common import Page
from app.services.inventory_service import (
    InsufficientStockError,
    ProductNotFoundError,
    register_movement,
)

router = APIRouter()

DbSession = Annotated[AsyncSession, Depends(get_db)]
CanMove = Annotated[User, Depends(require_permission(Permission.STOCK_MOVE))]
CanReadAudit = Annotated[User, Depends(require_permission(Permission.AUDIT_READ))]


#1 Registrar un movimiento de almacen (entrada, salida o ajuste)
@router.post(
    "/products/{product_id}/movements",
    response_model=AuditLogResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_movement(
    product_id: int,
    movement_in: StockMovementCreate,
    db: DbSession,
    current_user: CanMove,
):
    # Regla extra: un ADJUST reescribe el stock "a mano", solo ADMIN puede
    if movement_in.movement_type == MovementType.ADJUST and not has_permission(
        current_user.role, Permission.STOCK_ADJUST
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Acceso denegado. Se requiere el permiso: {Permission.STOCK_ADJUST.value}",
        )

    # Traduccion de errores de negocio -> codigos HTTP
    try:
        return await register_movement(db, product_id, movement_in, current_user)
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except InsufficientStockError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


#2 Consultar la bitacora con filtros avanzados (lo mas reciente primero)
@router.get("/audit-logs", response_model=Page[AuditLogDetailResponse])
async def list_audit_logs(
    db: DbSession,
    _: CanReadAudit,
    product_id: Annotated[int | None, Query(ge=1)] = None,
    user_id: Annotated[int | None, Query(ge=1)] = None,
    movement_type: MovementType | None = None,
    date_from: Annotated[date | None, Query(description="Desde (incluido), formato AAAA-MM-DD")] = None,
    date_to: Annotated[date | None, Query(description="Hasta (incluido), formato AAAA-MM-DD")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[AuditLogDetailResponse]:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="date_from no puede ser posterior a date_to",
        )

    # JOIN: cada fila trae el movimiento + sku/nombre del producto + correo del usuario
    query = (
        select(AuditLog, Product.sku, Product.name, User.email)
        .join(Product, Product.id == AuditLog.product_id)
        .join(User, User.id == AuditLog.user_id)
    )

    if product_id is not None:
        query = query.where(AuditLog.product_id == product_id)
    if user_id is not None:
        query = query.where(AuditLog.user_id == user_id)
    if movement_type is not None:
        query = query.where(AuditLog.movement_type == movement_type)
    if date_from is not None:
        query = query.where(AuditLog.created_at >= datetime.combine(date_from, time.min))
    if date_to is not None:
        # "< dia siguiente a las 00:00" incluye TODO el dia date_to
        next_day = datetime.combine(date_to + timedelta(days=1), time.min)
        query = query.where(AuditLog.created_at < next_day)

    total = await db.scalar(select(func.count()).select_from(query.subquery()))

    rows = await db.execute(
        query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).offset(offset)
    )

    items = [
        AuditLogDetailResponse(
            **AuditLogResponse.model_validate(log).model_dump(),
            product_sku=sku,
            product_name=name,
            user_email=email,
        )
        for log, sku, name, email in rows.all()
    ]
    return Page(items=items, total=total or 0, limit=limit, offset=offset)