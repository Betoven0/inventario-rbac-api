import { useState } from "react";
import { downloadAuditLogs, getAuditLogs, getProduct, getUsers } from "../api.js";
import Pager from "../components/Pager.jsx";
import { formatDate } from "../format.js";
import { useAction, useLoad } from "../hooks.js";
import { can, Permission } from "../permissions.js";

const PAGE_SIZE = 20;
const TYPE_LABELS = { IN: "Entrada", OUT: "Salida", ADJUST: "Ajuste" };
const NO_FILTERS = { movement_type: "", user_id: "", date_from: "", date_to: "" };

// Con routeId (#bitacora/3) muestra solo el historial de ese producto
export default function AuditView({ user, routeId }) {
  const [filters, setFilters] = useState({ ...NO_FILTERS, product_id: routeId });
  const [offset, setOffset] = useState(0);
  const exporting = useAction();
  const logs = useLoad(
    () => getAuditLogs({ ...filters, limit: PAGE_SIZE, offset }),
    [filters, offset],
  );
  const product = useLoad(async () => (routeId ? getProduct(routeId) : null), [routeId]);
  // Solo un Admin puede pedir la lista de usuarios; los demás filtran por sí mismos
  const people = useLoad(
    async () =>
      can(user, Permission.USER_MANAGE) ? (await getUsers({ limit: 100 })).items : [user],
    [user],
  );

  // El atributo name de cada campo coincide con el filtro de la API
  function handleFilter(event) {
    setFilters({ ...filters, [event.target.name]: event.target.value });
    setOffset(0);
  }

  const error = product.error ?? logs.error ?? people.error ?? exporting.error;

  return (
    <>
      <div className="heading">
        <div>
          <h2>{product.data ? `Historial de ${product.data.name}` : "Bitácora de movimientos"}</h2>
          {routeId && <a href="#bitacora">Ver todos los movimientos</a>}
        </div>
        {can(user, Permission.REPORT_EXPORT) && (
          <button
            type="button"
            className="button"
            disabled={exporting.busy}
            onClick={() => exporting.run(() => downloadAuditLogs(filters))}
          >
            Descargar CSV
          </button>
        )}
      </div>

      <div className="filters">
        <label className="field">
          Movimiento
          <select name="movement_type" value={filters.movement_type} onChange={handleFilter}>
            <option value="">Todos</option>
            {Object.entries(TYPE_LABELS).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </label>
        <label className="field">
          Usuario
          <select name="user_id" value={filters.user_id} onChange={handleFilter}>
            <option value="">Todos</option>
            {people.data?.map((person) => (
              <option key={person.id} value={person.id}>{person.email}</option>
            ))}
          </select>
        </label>
        <label className="field">
          Desde
          <input type="date" name="date_from" value={filters.date_from} onChange={handleFilter} />
        </label>
        <label className="field">
          Hasta
          <input type="date" name="date_to" value={filters.date_to} onChange={handleFilter} />
        </label>
      </div>

      {error && <p className="error" role="alert">{error}</p>}

      {!logs.error && logs.data?.items.length === 0 && (
        <p className="empty">Ningún movimiento coincide con estos filtros.</p>
      )}
      {!logs.error && logs.data?.items.length > 0 && (
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Movimientos">
          <table aria-busy={logs.loading}>
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Producto</th>
                <th>Movimiento</th>
                <th className="number">Cambio</th>
                <th className="number">Antes</th>
                <th className="number">Después</th>
                <th>Motivo</th>
                <th>Usuario</th>
              </tr>
            </thead>
            <tbody>
              {logs.data.items.map((log) => (
                <tr key={log.id}>
                  <td className="nowrap">{formatDate(log.created_at)}</td>
                  <td>
                    {log.product_name}
                    <span className="sku">{log.product_sku}</span>
                  </td>
                  <td>{TYPE_LABELS[log.movement_type]}</td>
                  <td className="number"><strong>{signed(log.new_stock - log.previous_stock)}</strong></td>
                  <td className="number">{log.previous_stock}</td>
                  <td className="number">{log.new_stock}</td>
                  <td>{log.reason}</td>
                  <td>{log.user_email}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {logs.data && !logs.error && <Pager page={logs.data} onChange={setOffset} />}
    </>
  );
}

const signed = (number) => (number > 0 ? `+${number}` : String(number));
