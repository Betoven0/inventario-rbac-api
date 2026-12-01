import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_password_hash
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

async def create_demo_users(db:AsyncSession)->None:
    for role, (email, full_name) in DEMO_USERS.items():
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