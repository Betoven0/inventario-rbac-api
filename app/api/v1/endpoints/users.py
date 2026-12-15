from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import require_permission
from app.core.config import settings
from app.core.permissions import Permission
from app.db.init_db import DEMO_USERS
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.common import Page
from app.schemas.user import UserResponse, UserRoleUpdate, UserStatusUpdate

router = APIRouter()

DbSession = Annotated[AsyncSession, Depends(get_db)]
CanManage = Annotated[User, Depends(require_permission(Permission.USER_MANAGE))]

#1 Cuentas que nadie  puede modificar mientras el modo demo este activo 
def _protected_emails() -> set[str]:
    if not settings.DEMO_MODE:
        return set()
    demo_emails = {email for email, _ in DEMO_USERS.values()}
    return demo_emails | {settings.FIRST_ADMIN_EMAIL.lower().strip()}

#2 buscar al usuario objetivo y aplica las reglas de  seguridad comunes
async def _get_target_user(db: AsyncSession, user_id: int, current_user: User) -> User:
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes modificar tu propia cuenta",
        )
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )
    if user.email in _protected_emails():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta cuenta esta protegida en el modo demo",
        )
    return user


#  Regla del ultimo admin: el sistema SIEMPRE debe conservar al menos un ADMIN activo
async def _ensure_not_last_admin(db: AsyncSession, user: User) -> None:
    if user.role != UserRole.ADMIN or not user.is_active:
        return  # el usuario no es un admin activo: no hay riesgo

    # with_for_update(): bloquea las filas de los admins hasta el commit.
    # Si otra peticion intenta lo mismo al mismo tiempo, espera su turno.
    # (PostgreSQL respeta el bloqueo; SQLite ya procesa las escrituras de una en una)
    result = await db.scalars(
        select(User.id)
        .where(User.role == UserRole.ADMIN, User.is_active.is_(True))
        .with_for_update()
    )
    if len(result.all()) <= 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No puedes dejar el sistema sin administradores activos",
        )

#3 listado de usuarios con filtros 

@router.get("", response_model=Page[UserResponse])
async def list_users(
    db: DbSession,
    _: CanManage,
    search: Annotated[str | None, Query(max_length=100, description="Busca en correo o nombre")] = None,
    role: UserRole | None = None,
    is_active: bool | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[UserResponse]:
    query = select(User)
    
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(User.email.ilike(pattern) | User.full_name.ilike(pattern))
    if role is not None:
        query = query.where(User.role == role)
    if is_active is not None:
        query = query.where(User.is_active == is_active)
    
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.scalars(query.order_by(User.id).limit(limit).offset(offset))
    
    return Page(
        items = [UserResponse.model_validate(u) for u in result.all()],
        total = total or 0,
        limit = limit,
        offset = offset
    )
    
#4 Cambiar  el rol de un usuario
    
@router.patch("/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: int,
    role_in: UserRoleUpdate,
    db: DbSession,
    current_user: CanManage,
) -> User:
    user = await _get_target_user(db, user_id, current_user)
    if role_in.role != UserRole.ADMIN:
            await _ensure_not_last_admin(db, user)
    user.role = role_in.role
    await db.commit()
    await db.refresh(user)
    return user


#5 activar / desactivar una cuenta
# efecto inmediato: get_current_user revisa is_active en CADA peticion,
#  asi que el token que el usuario ya tenia deja de servir al instante.
@router.patch("/{user_id}/status", response_model=UserResponse)
async def update_user_status(
    user_id: int,
    status_in: UserStatusUpdate,
    db: DbSession,
    current_user: CanManage,
) -> User:
    user = await _get_target_user(db, user_id, current_user)
    if not status_in.is_active:
        await _ensure_not_last_admin(db, user)
    user.is_active = status_in.is_active
    await db.commit()
    await db.refresh(user)
    return user