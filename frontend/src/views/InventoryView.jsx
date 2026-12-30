import { useState } from "react";
import { downloadInventory, getCategories, getProducts } from "../api.js";
import MovementForm from "../components/MovementForm.jsx";
import Pager from "../components/Pager.jsx";
import ProductForm from "../components/ProductForm.jsx";
import ProductList from "../components/ProductList.jsx";
import StockRack from "../components/StockRack.jsx";
import { useAction, useDebounced, useLoad } from "../hooks.js";
import { can, Permission } from "../permissions.js";

const PAGE_SIZE = 20;

export default function InventoryView({ user }) {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [onlyLow, setOnlyLow] = useState(false);
  const [offset, setOffset] = useState(0);
  const [dialog, setDialog] = useState(null); // { type: "move" | "edit" | "create", product }
  const [notice, setNotice] = useState("");
  const exporting = useAction();

  const searchText = useDebounced(search.trim());
  const lowStock = onlyLow ? true : null;

  const products = useLoad(
    () =>
      getProducts({ search: searchText, category, low_stock: lowStock, limit: PAGE_SIZE, offset }),
    [searchText, category, onlyLow, offset],
  );
  // Resumen de todo el almacén, sin importar los filtros
  const summary = useLoad(async () => {
    const [categories, low, all] = await Promise.all([
      getCategories(),
      getProducts({ low_stock: true, limit: 100 }),
      getProducts({ limit: 100 }),
    ]);
    // Los que están en alerta van siempre, aunque haya más de 100 productos
    const others = all.items.filter((product) => !product.low_stock_alert);
    return { categories, lowCount: low.total, rack: [...low.items, ...others] };
  }, []);

  // Al cambiar un filtro se vuelve a la primera página
  const filterWith = (setter) => (value) => {
    setter(value);
    setOffset(0);
  };

  function handleSaved(message) {
    setDialog(null);
    setNotice(message);
    products.reload();
    summary.reload();
  }

  const error = products.error ?? summary.error ?? exporting.error;
  const categories = summary.data?.categories ?? [];
  const openMove =
    can(user, Permission.STOCK_MOVE) && ((product) => setDialog({ type: "move", product }));

  return (
    <>
      <section className="stage">
        <h2>{summary.data && lowMessage(summary.data.lowCount)}</h2>
        {summary.data && <StockRack products={summary.data.rack} onMove={openMove} />}
      </section>

      <div className="toolbar">
        <div className="actions">
          {can(user, Permission.REPORT_EXPORT) && (
            <button
              type="button"
              className="button"
              disabled={exporting.busy}
              onClick={() =>
                exporting.run(() => downloadInventory({ category, low_stock: lowStock }))
              }
            >
              Descargar CSV
            </button>
          )}
          {can(user, Permission.PRODUCT_WRITE) && (
            <button
              type="button"
              className="button primary"
              onClick={() => setDialog({ type: "create" })}
            >
              Agregar producto
            </button>
          )}
        </div>
        <div className="filters">
          <label className="field grow">
            Buscar por nombre o SKU
            <input
              type="search"
              maxLength={100}
              value={search}
              onChange={(event) => filterWith(setSearch)(event.target.value)}
            />
          </label>
          <label className="field">
            Categoría
            <select
              value={category}
              onChange={(event) => filterWith(setCategory)(event.target.value)}
            >
              <option value="">Todas</option>
              {categories.map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={onlyLow}
              onChange={(event) => filterWith(setOnlyLow)(event.target.checked)}
            />
            Solo por reponer
          </label>
        </div>
      </div>
      {searchText && can(user, Permission.REPORT_EXPORT) && (
        <p className="hint">El CSV respeta la categoría y el stock, pero no la búsqueda.</p>
      )}

      {error && <p className="error" role="alert">{error}</p>}
      <p className="notice" role="status">{notice}</p>

      {products.data && (
        <div aria-busy={products.loading}>
          <ProductList
            products={products.data.items}
            onMove={openMove}
            showHistory={can(user, Permission.AUDIT_READ)}
            onEdit={
              can(user, Permission.PRODUCT_WRITE) &&
              ((product) => setDialog({ type: "edit", product }))
            }
          />
          <Pager page={products.data} onChange={setOffset} />
        </div>
      )}

      {dialog?.type === "move" && (
        <MovementForm
          product={dialog.product}
          canAdjust={can(user, Permission.STOCK_ADJUST)}
          onSaved={handleSaved}
          onClose={() => setDialog(null)}
        />
      )}
      {(dialog?.type === "create" || dialog?.type === "edit") && (
        <ProductForm
          product={dialog.product}
          categories={categories}
          onSaved={handleSaved}
          onClose={() => setDialog(null)}
        />
      )}
    </>
  );
}

function lowMessage(count) {
  if (count === 0) return "Todo está sobre su mínimo";
  if (count === 1) return "1 producto por reponer";
  return `${count} productos por reponer`;
}
