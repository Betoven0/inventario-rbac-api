import { useEffect, useState } from "react";
import { loginDemo, logout, restoreSession } from "./api.js";
import RoleSwitcher from "./components/RoleSwitcher.jsx";
import { useAction, useRoute, useSlow } from "./hooks.js";
import { can, Permission } from "./permissions.js";
import AccessView from "./views/AccessView.jsx";
import AuditView from "./views/AuditView.jsx";
import InventoryView from "./views/InventoryView.jsx";
import UsersView from "./views/UsersView.jsx";

// `id` es lo que aparece en la URL: #inventario, #bitacora, #usuarios
const VIEWS = [
  { id: "inventario", label: "Inventario", Component: InventoryView },
  { id: "bitacora", label: "Bitácora", Component: AuditView, permission: Permission.AUDIT_READ },
  { id: "usuarios", label: "Usuarios", Component: UsersView, permission: Permission.USER_MANAGE },
];
const ACCESS_PAGE = "entrar";

export default function App() {
  // `count` sube en cada entrada para que la sección se cargue de nuevo,
  // incluso si se vuelve a entrar con el mismo usuario
  const [session, setSession] = useState({ user: null, count: 0 });
  const { run, busy, error } = useAction();
  const route = useRoute();
  const { user } = session;
  const slow = useSlow(busy && !user);

  function startSession(newUser) {
    setSession((previous) => ({ user: newUser, count: previous.count + 1 }));
    if (window.location.hash.startsWith(`#${ACCESS_PAGE}`)) {
      window.location.hash = VIEWS[0].id;
    }
  }

  const enterAs = (role) => run(async () => startSession(await loginDemo(role)));

  function leave() {
    logout();
    setSession((previous) => ({ ...previous, user: null }));
    window.location.hash = ACCESS_PAGE;
  }

  useEffect(() => {
    run(async () => {
      const restored = await restoreSession();
      setSession((previous) => ({ user: restored, count: previous.count + 1 }));
    });
  }, []);

  // Solo las secciones permitidas. Si el rol no puede ver la elegida, se muestra Inventario
  const views = VIEWS.filter((view) => !view.permission || (user && can(user, view.permission)));
  const current = views.find((view) => view.id === route.page) ?? views[0];
  const showAccess = user ? route.page === ACCESS_PAGE : !busy;

  return (
    <>
      <header className="masthead">
        <div className="topbar">
          <div>
            <h1>Inventario</h1>
            {user && (
              <p className="account">
                {user.isDemo ? (
                  <a href={`#${ACCESS_PAGE}`}>Entrar con mi cuenta</a>
                ) : (
                  <>
                    {user.full_name || user.email}
                    <button type="button" onClick={leave}>Salir</button>
                  </>
                )}
              </p>
            )}
          </div>
          <RoleSwitcher user={user} onChange={enterAs} disabled={busy} />
        </div>
        {user && (
          <nav className="tabs" aria-label="Secciones">
            {views.map((view) => (
              <a
                key={view.id}
                href={`#${view.id}`}
                aria-current={!showAccess && view === current ? "page" : undefined}
              >
                {view.label}
              </a>
            ))}
          </nav>
        )}
      </header>
      <main className="page">
        {error && <p className="error" role="alert">{error}</p>}
        {!user && busy && (
          <p role="status">
            {slow
              ? "El servidor está despertando. La primera carga puede tardar hasta un minuto."
              : "Cargando inventario…"}
          </p>
        )}
        {showAccess && <AccessView onEnter={startSession} />}
        {/* key: al cambiar de sesión o de historial la sección empieza de cero */}
        {user && !showAccess && (
          <current.Component
            key={`${session.count}-${route.id ?? ""}`}
            user={user}
            routeId={route.id}
          />
        )}
      </main>
    </>
  );
}
