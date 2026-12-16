import csv
import io
from collections.abc import AsyncIterator, Iterable
from datetime import date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import Select, select

from app.api.v1.deps import require_permission
from app.core.permissions import Permission
from app.db.session import AsyncSessionLocal
from app.models.audit import AuditLog, MovementType
from app.models.product import Product
from app.models.user import User

router = APIRouter()

CanExport = Annotated[User, Depends(require_permission(Permission.REPORT_EXPORT))]

CHUNK_ROWS = 500  # filas por "trozo" enviado al cliente


#1 Proteccion contra "CSV injection": si una celda empieza con = + - @
#  Excel la ejecuta como FORMULA. Le anteponemos ' para que sea solo texto.
def _safe(value: object) -> object:
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


#2 Generador que convierte filas en texto CSV y lo entrega por trozos.
#  Nunca tiene el archivo completo en memoria: lee de la BD con stream()
#  y envia cada CHUNK_ROWS filas. Sirve igual con 10 filas que con 1 millon.
async def _stream_csv(
    header: list[str],
    query: Select,
    to_row,
) -> AsyncIterator[str]:
    buffer = io.StringIO()          # "archivo" en memoria
    writer = csv.writer(buffer)     # escribe CSV dentro del buffer

    def flush() -> str:             # saca el contenido y vacia el buffer
        data = buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)
        return data

    yield "\ufeff"                  # BOM: Excel muestra bien acentos y ñ
    writer.writerow(header)

    # Sesion PROPIA: el generador sigue vivo despues de que el endpoint retorna,
    # asi que no usamos la sesion de Depends(get_db) (podria cerrarse antes).
    async with AsyncSessionLocal() as db:
        result = await db.stream(query)      # lee fila por fila, no todo junto
        count = 0
        async for row in result:
            writer.writerow([_safe(v) for v in to_row(row)])
            count += 1
            if count % CHUNK_ROWS == 0:      # cada 500 filas...
                yield flush()                # ...envia el trozo
    yield flush()                            # envia lo que sobro
    
def _csv_response(generator: AsyncIterator[str], prefix: str) -> StreamingResponse:
    filename = f"{prefix}_{date.today().isoformat()}.csv"
    return StreamingResponse(
        generator,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


#3 Reporte de inventario (solo ADMIN, permiso report:export)
@router.get("/inventory.csv")
async def export_inventory(
    _: CanExport,
    category: Annotated[str | None, Query(max_length=80)] = None,
    low_stock: Annotated[bool | None, Query(description="true = solo productos en alerta")] = None,
) -> StreamingResponse:
    query = select(Product)
    if category:
        query = query.where(Product.category == category)
    if low_stock is True:
        query = query.where(Product.stock <= Product.min_stock)
    elif low_stock is False:
        query = query.where(Product.stock > Product.min_stock)
    query = query.order_by(Product.sku)

    header = ["sku", "nombre", "categoria", "precio_unitario", "stock",
              "stock_minimo", "alerta_stock_bajo", "actualizado"]

    def to_row(row) -> Iterable[object]:
        p: Product = row[0]
        return [p.sku, p.name, p.category, f"{p.unit_price:.2f}", p.stock,
                p.min_stock, "SI" if p.stock <= p.min_stock else "NO",
                p.updated_at.isoformat() if p.updated_at else ""]

    return _csv_response(_stream_csv(header, query, to_row), "inventario")


#4 Reporte de la bitacora (kardex) con los mismos filtros que /audit-logs
@router.get("/audit-logs.csv")
async def export_audit_logs(
    _: CanExport,
    product_id: Annotated[int | None, Query(ge=1)] = None,
    user_id: Annotated[int | None, Query(ge=1)] = None,
    movement_type: MovementType | None = None,
    date_from: Annotated[date | None, Query(description="Desde (incluido), AAAA-MM-DD")] = None,
    date_to: Annotated[date | None, Query(description="Hasta (incluido), AAAA-MM-DD")] = None,
) -> StreamingResponse:
    # Validamos ANTES de empezar el stream: una vez enviado el primer byte
    # ya no se puede cambiar el codigo HTTP a un error.
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="date_from no puede ser posterior a date_to",
        )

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
        next_day = datetime.combine(date_to + timedelta(days=1), time.min)
        query = query.where(AuditLog.created_at < next_day)
    query = query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())

    header = ["fecha", "sku", "producto", "tipo", "cantidad",
              "stock_anterior", "stock_nuevo", "usuario", "motivo"]

    def to_row(row) -> Iterable[object]:
        log, sku, name, email = row
        return [log.created_at.isoformat(), sku, name, log.movement_type, log.quantity,
                log.previous_stock, log.new_stock, email, log.reason or ""]

    return _csv_response(_stream_csv(header, query, to_row), "bitacora")
