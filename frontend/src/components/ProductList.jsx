import { formatMoney } from "../format.js";
import StockBar from "./StockBar.jsx";

// onMove, onEdit y showHistory dependen de los permisos del rol
export default function ProductList({ products, onMove, onEdit, showHistory }) {
  if (products.length === 0) {
    return <p className="empty">Ningún producto coincide con estos filtros.</p>;
  }

  const categories = [...new Set(products.map((product) => product.category))].sort();

  return categories.map((category) => (
    <section key={category} className="category">
      <h3>{category}</h3>
      <ul>
        {products
          .filter((product) => product.category === category)
          .map((product) => (
            <ProductRow
              key={product.id}
              product={product}
              onMove={onMove}
              onEdit={onEdit}
              showHistory={showHistory}
            />
          ))}
      </ul>
    </section>
  ));
}

function ProductRow({ product, onMove, onEdit, showHistory }) {
  const low = product.low_stock_alert;
  return (
    <li className="product">
      <div>
        <strong>{product.name}</strong>
        <span className="sku">
          <span>{product.sku}</span> <span>{formatMoney(product.unit_price)}</span>
        </span>
      </div>
      <StockBar stock={product.stock} minStock={product.min_stock} low={low} />
      <div className="stock">
        <strong>{product.stock}</strong>
        <span>mínimo {product.min_stock}</span>
      </div>
      <span className="status">{low && (product.stock === 0 ? "Agotado" : "Reponer")}</span>
      {(onMove || onEdit || showHistory) && (
        <div className="actions">
          {onMove && (
            <button
              type="button"
              className="button"
              aria-label={`Mover ${product.name}`}
              onClick={() => onMove(product)}
            >
              Mover
            </button>
          )}
          {onEdit && (
            <button
              type="button"
              className="button"
              aria-label={`Editar ${product.name}`}
              onClick={() => onEdit(product)}
            >
              Editar
            </button>
          )}
          {showHistory && (
            <a
              className="button"
              href={`#bitacora/${product.id}`}
              aria-label={`Historial de ${product.name}`}
            >
              Historial
            </a>
          )}
        </div>
      )}
    </li>
  );
}
