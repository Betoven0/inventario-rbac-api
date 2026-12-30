// Mismos nombres que app/core/permissions.py.
// Esto solo decide qué se muestra: quien protege los datos es la API.
export const Permission = {
  PRODUCT_WRITE: "product:write",
  STOCK_MOVE: "stock:move",
  STOCK_ADJUST: "stock:adjust",
  AUDIT_READ: "audit:read",
  REPORT_EXPORT: "report:export",
  USER_MANAGE: "user:manage",
};

export function can(user, permission) {
  return user.permissions.includes(permission);
}
