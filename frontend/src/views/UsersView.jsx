import { useState } from "react";
import { getUsers, updateUserRole, updateUserStatus } from "../api.js";
import Pager from "../components/Pager.jsx";
import { ROLES } from "../components/RoleSwitcher.jsx";
import { useAction, useDebounced, useLoad } from "../hooks.js";

const PAGE_SIZE = 20;

export default function UsersView({ user: currentUser }) {
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [notice, setNotice] = useState("");
  const saving = useAction();
  const searchText = useDebounced(search.trim());
  const users = useLoad(
    () => getUsers({ search: searchText, limit: PAGE_SIZE, offset }),
    [searchText, offset],
  );

  function save(request, message) {
    setNotice("");
    saving.run(async () => {
      await request();
      setNotice(message);
      users.reload();
    });
  }

  const error = saving.error ?? users.error;

  return (
    <>
      <div className="heading">
        <h2>Usuarios</h2>
      </div>

      <div className="filters">
        <label className="field grow">
          Buscar por nombre o correo
          <input
            type="search"
            maxLength={100}
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setOffset(0);
            }}
          />
        </label>
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      <p className="notice" role="status">{notice}</p>

      {users.data?.items.length === 0 && (
        <p className="empty">Ningún usuario coincide con la búsqueda.</p>
      )}
      {users.data?.items.length > 0 && (
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Usuarios">
          <table aria-busy={users.loading}>
            <thead>
              <tr>
                <th>Usuario</th>
                <th>Rol</th>
                <th>Estado</th>
                <th>Acceso</th>
              </tr>
            </thead>
            <tbody>
              {users.data.items.map((user) => {
                const isMe = user.id === currentUser.id;
                return (
                  <tr key={user.id}>
                    <td>
                      <strong>{user.full_name ?? user.email}</strong>
                      <span className="sku">{user.email}</span>
                    </td>
                    <td>
                      <select
                        aria-label={`Rol de ${user.email}`}
                        value={user.role}
                        disabled={isMe || saving.busy}
                        onChange={(event) => {
                          const role = event.target.value;
                          save(
                            () => updateUserRole(user.id, role),
                            `Rol actualizado: ${user.email}`,
                          );
                        }}
                      >
                        {ROLES.map((role) => (
                          <option key={role.value} value={role.value}>{role.label}</option>
                        ))}
                      </select>
                    </td>
                    <td>{user.is_active ? "Activo" : "Desactivado"}</td>
                    <td>
                      {isMe ? (
                        "Tu cuenta"
                      ) : (
                        <button
                          type="button"
                          className="button"
                          disabled={saving.busy}
                          aria-label={`${user.is_active ? "Desactivar" : "Activar"} ${user.email}`}
                          onClick={() =>
                            save(
                              () => updateUserStatus(user.id, !user.is_active),
                              `Cuenta ${user.is_active ? "desactivada" : "activada"}: ${user.email}`,
                            )
                          }
                        >
                          {user.is_active ? "Desactivar" : "Activar"}
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {users.data && <Pager page={users.data} onChange={setOffset} />}
    </>
  );
}
