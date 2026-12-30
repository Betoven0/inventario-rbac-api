export const ROLES = [
  { value: "ADMIN", label: "Admin" },
  { value: "OPERATOR", label: "Operador" },
  { value: "VIEWER", label: "Visor" },
];

// Traduce los permisos de la API a frases para el usuario
const PERMISSION_LABELS = {
  "product:read": "ver el inventario",
  "product:write": "editar productos",
  "stock:move": "registrar entradas y salidas",
  "stock:adjust": "ajustar existencias",
  "audit:read": "consultar la bitácora",
  "report:export": "descargar reportes",
  "user:manage": "administrar usuarios",
};

const listFormat = new Intl.ListFormat("es", { type: "conjunction" });

export default function RoleSwitcher({ user, onChange, disabled }) {
  const actions = Object.keys(PERMISSION_LABELS)
    .filter((permission) => user?.permissions.includes(permission))
    .map((permission) => PERMISSION_LABELS[permission]);

  return (
    <div className="role-switcher">
      <div className="role-options" role="group" aria-label="Ver como">
        <span aria-hidden="true">Ver como</span>
        {ROLES.map((role) => (
          <button
            key={role.value}
            type="button"
            aria-pressed={Boolean(user?.isDemo) && user.role === role.value}
            disabled={disabled}
            onClick={() => onChange(role.value)}
          >
            {role.label}
          </button>
        ))}
      </div>
      <p className="role-summary" aria-live="polite">
        {user && `${user.isDemo ? "Este rol" : "Tu cuenta"} puede ${listFormat.format(actions)}.`}
      </p>
    </div>
  );
}
