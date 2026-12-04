from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import require_permission
from app.core.permissions import Permission
from app.db.session import get_db
from app.models.audit import AuditLog, MovementType
from app.models.product import Product
from app.models.user import User
from app.schemas.common import Page
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate

router = APIRouter()

DbSession = Annotated[AsyncSession, Depends(get_db)]
CanRead = Annotated[User, Depends(require_permission(Permission.PRODUCT_READ))]
CanWrite = Annotated[User, Depends(require_permission(Permission.PRODUCT_WRITE))]


#1 Listado con filtros avanzados y paginacion (todos los roles)
@router.get("", response_model=Page[ProductResponse])
async def list_products(
    db: DbSession,
    _: CanRead,
    search: Annotated[str | None, Query(max_length=100, description="Busca en nombre o SKU")] = None,
    category: Annotated[str | None, Query(max_length=80)] = None,
    low_stock: Annotated[bool | None, Query(description="true = solo productos en alerta")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[ProductResponse]:
    query = select(Product)

    # Los filtros se van "apilando" solo si el cliente los manda
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(or_(Product.name.ilike(pattern), Product.sku.ilike(pattern)))
    if category:
        query = query.where(Product.category == category)
    if low_stock is True:
        query = query.where(Product.stock <= Product.min_stock)
    elif low_stock is False:
        query = query.where(Product.stock > Product.min_stock)

    # Total con los MISMOS filtros (para que el frontend sepa cuantas paginas hay)
    total = await db.scalar(select(func.count()).select_from(query.subquery()))

    result = await db.scalars(query.order_by(Product.name).limit(limit).offset(offset))
    return Page(
        items=[ProductResponse.model_validate(p) for p in result.all()],
        total=total or 0,
        limit=limit,
        offset=offset,
    )


#2 Categorias existentes (para el <select> de filtros del frontend)
#  OJO: va ANTES de "/{product_id}" o FastAPI intentaria convertir "categories" a int
@router.get("/categories", response_model=list[str])
async def list_categories(db: DbSession, _: CanRead) -> list[str]:
    result = await db.scalars(select(Product.category).distinct().order_by(Product.category))
    return list(result.all())


#3 Detalle de un producto
@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, db: DbSession, _: CanRead) -> Product:
    product = await db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado")
    return product


#4 Alta de producto (solo ADMIN). El stock inicial queda registrado en la bitacora
@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    product_in: ProductCreate,
    db: DbSession,
    current_user: CanWrite,
) -> Product:
    existing = await db.scalar(select(Product).where(Product.sku == product_in.sku))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El SKU ya existe")

    data = product_in.model_dump(exclude={"initial_stock"})
    product = Product(**data, stock=product_in.initial_stock)
    db.add(product)

    try:
        await db.flush()  # manda el INSERT para obtener product.id, SIN hacer commit aun

        if product_in.initial_stock > 0:
            db.add(AuditLog(
                product_id=product.id,
                user_id=current_user.id,
                movement_type=MovementType.IN,
                quantity=product_in.initial_stock,
                previous_stock=0,
                new_stock=product_in.initial_stock,
                reason="Stock inicial al dar de alta el producto",
            ))

        await db.commit()  # producto + bitacora juntos, o ninguno
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El SKU ya existe")

    await db.refresh(product)
    return product


#5 Edicion parcial (solo ADMIN). El stock NO se edita aqui: solo via movimientos
@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_in: ProductUpdate,
    db: DbSession,
    _: CanWrite,
) -> Product:
    product = await db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado")

    # exclude_unset: solo cambia los campos que el cliente realmente envio
    changes = product_in.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)
    return product