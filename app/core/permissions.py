from enum import StrEnum

from app.models.user import UserRole


#1 acciones concretas del sistema (formato " recurso:accion")
class Permission(StrEnum):
    PRODUCT_READ = "product:read"        # ver inventario
    PRODUCT_WRITE = "product:write"      # crear/editar productos y precios
    STOCK_MOVE = "stock:move"            # registrar entradas (IN) y salidas (OUT)
    STOCK_ADJUST = "stock:adjust"        # ajuste por conteo fisico (ADJUST)
    AUDIT_READ = "audit:read"            # consultar la bitacora
    REPORT_EXPORT = "report:export"      # descargar reportes CSV
    USER_MANAGE = "user:manage"          # cambiar roles / desactivar usuarios
    
#2 Matriz de permisos: UNICA fuente de verdad del RBAC
#  El backend la usa para proteger endpoints y el frontend la recibe
#  en /auth/me para mostrar u ocultar botones.
ROLE_PERMISSIONS: dict[UserRole, frozenset[Permission]] = {
    UserRole.ADMIN: frozenset(Permission),  # todos los permisos
    UserRole.OPERATOR: frozenset({
        Permission.PRODUCT_READ,
        Permission.STOCK_MOVE,
        Permission.AUDIT_READ,
    }),
    UserRole.VIEWER: frozenset({
        Permission.PRODUCT_READ,
    }),
}

def get_permissions(role: UserRole | str) -> list[str]:
    '''Lista ordenada de permisos de un rol ( Para evitarla al frontend )'''
    return sorted(ROLE_PERMISSIONS[UserRole(role)])

def has_permission(role: UserRole | str, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS[UserRole(role)]