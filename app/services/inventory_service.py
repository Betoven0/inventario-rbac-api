from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog, MovementType
from app.models.product import Product
from app.models.user import User
from app.schemas.audit import StockMovementCreate


#1 errores de dominioL el servicio no sabe de HTTP, el endpoint los traduce
class ProductNotFoundError(Exception):
    def __init__(self, product_id: int):
        self.product_id = product_id
        super().__init__(f"Producto {product_id} no encontrado")

class InsufficientStockError(Exception):
    def __init__(self, available: int, requested:int):
        self.available = available
        self.requested = requested
        super().__init__(
            f"stock insuficiente: disponible {available}, solicitado {requested}"
        )

#2 Registrar un movimiento d e almacen + su bitacora en UNA sola transaccion

async def register_movement(
    db: AsyncSession,
    product_id: int,
    data: StockMovementCreate,
    user: User
) -> AuditLog:
    product = await db.get(Product, product_id)
    if product is None:
        raise ProductNotFoundError(product_id)
    
    qty= data.quantity
    stock_before = product.stock # Foto previa (se usa en ADJUST y en el error)

    #3 Update atomico: la BD calcula y valida en una sola instruccion
    stmt = update(Product).where(Product.id == product_id)
    
    if data.movement_type == MovementType.IN:
        stmt = stmt.values(stock=Product.stock + qty)
    elif data.movement_type == MovementType.OUT:
        #Candado anti-negativos: si no alcanza el WHERE no encuentra la fila
        stmt = stmt.where(Product.stock >= qty).values(stock=Product.stock - qty)
    else: #ADJUST: el conteo fisico fija el valor absoluto
        stmt = stmt.values(stock=qty)
    
    result = await db.execute(stmt.returning(Product.stock))
    new_stock = result.scalar_one_or_none() 
    
    if new_stock is None:
        await db.rollback()
        raise InsufficientStockError(available=stock_before, requested=qty)
    
    #4 Reconstruir el stock previo a partir del valor real que devolvio la BD
    if data.movement_type == MovementType.IN:
        previous_stock = new_stock - qty
    elif data.movement_type == MovementType.OUT:
        previous_stock = new_stock + qty
    else:
        # Nota: en ADJUST el "antes" proviene de la lectura previa (ventana minima de carrera)
        previous_stock = stock_before
        
    #5 bitacora inmutable: quien, que, cuanto habia y cuanto quedo 
    log= AuditLog(
        product_id = product_id,
        user_id = user.id,
        movement_type=data.movement_type,
        quantity= qty,
        previous_stock=previous_stock,
        new_stock= new_stock,
        reason=data.reason
    )
    db.add(log)
    await db.commit() #Stock + bitacora se guardan juntos o ninguno
    await db.refresh(log) #trae created_at generado por la BD
    return log