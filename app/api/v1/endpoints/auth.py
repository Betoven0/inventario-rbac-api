from typing import Annotated
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    get_password_hash,
    verify_password,
)
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.user import Token, UserCreate, UserResponse
from app.core.config import settings
from app.db.init_db import DEMO_USERS

router = APIRouter()

#regustro publico Siempre nace como VIEWER
#  Si dejaramos que el cliente eligiera el rol, cualquiera podria
#  registrarse como ADMIN (escalada de privilegios).

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_in: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    existing = await db.scalar(select(User).where(User.email == user_in.email))
    if existing: 
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail= 'El correo ya esta registrado'
        )
    
    user = User(
        email=user_in.email,
        full_name = user_in.full_name,
        hashed_password = get_password_hash(user_in.password),
        role = UserRole.VIEWER #ignora el rola que mande el cliente
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        #dos registros simultaneos con el mismo correo: la BD (unique) decide
        await db.rollback()
        raise HTTPException(
            status_code = status.HTTP_409_CONFLICT,
            detail= 'El correo ya  esta registrado'
        )
    await db.refresh(user)
    return user

#2Login: devuelve un JWT con el rol adentro 
@router.post("/login", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)]
) ->Token:
    email = form_data.username.lower().strip()  # OAuth2 llama "username" al correo
    user = await db.scalar(select(User).where(User.email == email))

    # Anti timing-attack: SIEMPRE se ejecuta bcrypt, exista o no el usuario.
    # Asi un atacante no puede adivinar que correos existen midiendo el tiempo.
    hashed = user.hashed_password if user else DUMMY_PASSWORD_HASH
    password_ok = verify_password(form_data.password, hashed)
    
    if user is None or not password_ok:
        raise HTTPException(
            status_code= status.HTTP_401_UNAUTHORIZED,
            detail= "Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"}
        )
    if not user.is_active:
        raise HTTPException(
            status_code= status.HTTP_403_FORBIDDEN,
            detail= "Cuenta desactivada",
        )
    
    token = create_access_token(subject=user.id, role=user.role)
    return Token(access_token=token, role=user.role)

#3 Perfil del usuario autenticado(Sirve para probar el token)

@router.get("/me", response_model = UserResponse) 
async def read_me(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    return current_user   


#4 Login demo, entra como cualquier rol con un clic
@router.post("/demo-login/{role}", response_model=Token)
async def demo_login(
    role: UserRole,
    db: Annotated[AsyncSession,Depends(get_db)]
) -> Token:
    if not settings.DEMO_MODE:
        #con el modo demo apagado el endpoint no existe
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")
    email, _ = DEMO_USERS[role]
    user = await db.scalar(select(User).where(User.email == email))
    if user is None: 
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail = "Usuarios demo no inicializados"
    )
    
    token = create_access_token(
        subject = user.id,
        role=user.role,
        expires_delta=timedelta(hours=2) #Tiempo de la sesion
    )
    return Token(access_token=token, role=user.role)