import secrets
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.audit import AuditLog, MovementType
from app.models.product import Product
from app.models.user import User, UserRole


#1 Bootstrap: garantiza que exista el administrador inicial
#Es idempotente: se puede ejecutar en cada arranque sin duplicar nada
async def create_first_admin(db: AsyncSession) -> None:
    email = settings.FIRST_ADMIN_EMAIL.lower().strip()
    user = await db.scalar(select(User).where(User.email == email))
    
    if user is None:
        user = User(
            email=email,
            full_name="Administrador",
            hashed_password= get_password_hash(settings.FIRST_ADMIN_PASSWORD),
            role = UserRole.ADMIN
        )
        db.add(user)
    elif user.role != UserRole.ADMIN:
        #El correo ya existia com usuario comun: se promueve
        user.role = UserRole.ADMIN
    else: 
        return #Ya existe ya ya es admin, no hay nada que hacer
    
    await db.commit()    


DEMO_USERS: dict[UserRole, tuple[str, str]] ={
    UserRole.ADMIN: ("admin.demo@inventario.com", "Admin Demo"),
    UserRole.OPERATOR: ("operador.demo@inventario.com", "Operador Demo"),
    UserRole.VIEWER: ("visor.demo@inventario.com", "Visor Demo"),
}

# Empleados de ejemplo SIN proteccion: el Admin demo puede cambiar su rol o
# desactivarlos. No van en DEMO_USERS porque esas cuentas estan protegidas.
SAMPLE_USERS: list[tuple[str, str, UserRole]] = [
    ("ana.torres@example.com", "Ana Torres", UserRole.OPERATOR),
    ("luis.mendoza@example.com", "Luis Mendoza", UserRole.VIEWER),
]

async def create_demo_users(db:AsyncSession)->None:
    demo_users = [(email, full_name, role) for role, (email, full_name) in DEMO_USERS.items()]
    for email, full_name, role in demo_users + SAMPLE_USERS:
        exists = await db.scalar (select(User).where(User.email == email))
        if exists is None:
            db.add(User(
                email=email,
                full_name=full_name,
                role = role,
                # Contraseña aleatoria que nadie conoce: solo se entra via demo-login
                hashed_password = get_password_hash(secrets.token_urlsafe(32))
            ))
    await db.commit()
    
#3 Catalogo de ejemplo para la demo (algunos ya en alerta de stock bajo)
#  (sku, nombre, categoria, precio, stock, stock_minimo)
DEMO_PRODUCTS = [
    ("LAP-DELL-001", "Laptop Dell Latitude 5440", "Computo", "18999.00", 12, 5),
    ("LAP-HP-002", "Laptop HP ProBook 450", "Computo", "16499.00", 3, 5),
    ("MON-LG-001", "Monitor LG 27 pulgadas 4K", "Computo", "7299.00", 20, 8),
    ("TEC-LOG-001", "Teclado Logitech MX Keys", "Accesorios", "2199.00", 35, 10),
    ("MOU-LOG-001", "Mouse Logitech MX Master 3S", "Accesorios", "1899.00", 4, 10),
    ("CAB-HDMI-001", "Cable HDMI 2.1 de 2 m", "Accesorios", "249.00", 150, 30),
    ("SIL-ERG-001", "Silla ergonomica de oficina", "Mobiliario", "4599.00", 6, 4),
    ("ESC-ELV-001", "Escritorio elevable electrico", "Mobiliario", "8999.00", 0, 2),
]

async def create_demo_products(db:AsyncSession) -> None:
    has_products = await db.scalar(select(Product.id).limit(1))
    if has_products:
        return #solo lo hace si el catalogo esta vacio
    
    admin = await db.scalar(
        select(User).where(User.email == settings.FIRST_ADMIN_EMAIL.lower().strip())
    )
    if admin is None:
        return
    
    for sku, name, category, price, stock, min_stock in DEMO_PRODUCTS:
         product = Product(
            sku=sku,
            name=name,
            category=category,
            unit_price=Decimal(price),
            stock=stock,
            min_stock=min_stock,
        )
         db.add(product)
         await db.flush() #obtener product.id
         
         if stock > 0:
             db.add(AuditLog(
                product_id=product.id,
                user_id=admin.id,
                movement_type=MovementType.IN,
                quantity=stock,
                previous_stock=0,
                new_stock=stock,
                reason="Carga inicial del catalogo demo",
             ))
    await db.commit()