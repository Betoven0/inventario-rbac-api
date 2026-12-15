from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    field_validator,
)

from app.core.permissions import get_permissions
from app.models.user import UserRole


#1 Esquema base de Usuario con normalizacion automatica de correo
class UserBase(BaseModel):
    email : EmailStr
    full_name: str | None = Field(default=None, max_length = 150)
    
    @field_validator('email')
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).lower().strip()
    
    #2 Datos para registrar un Usuario nuevo
class UserCreate(UserBase):
    password: str= Field(min_length=8, max_length=72)
    
    @field_validator("password")
    @classmethod
    def password_max_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError('La contraseña excede 72 bytes(limite de bcrypt)')
        return value 
    
    
#SOLO ADMIN: cambia el rol de un usuario
class UserRoleUpdate(BaseModel):
    role: UserRole
    
#  Solo ADMIN: activar o desactivar una cuenta
class UserStatusUpdate(BaseModel):
    is_active: bool
    
#3 Datos que devuelve la API(sin contraseña)
class UserResponse(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
    
    @computed_field
    @property
    def permissions(self)-> list[str]:
        '''el frontend usa esta lista para mostrar/ocultar acciones'''
        return get_permissions(self.role)
    
    #4 Esquemas del Token JWT (incluye el Rol adentro del Token)
    
class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'
    role: UserRole
        
class TokenPayload(BaseModel):
    sub: str | None = None
    role: str | None = None
    exp: int | None = None