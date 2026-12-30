// Rack dibujado con el stock real. El mínimo equivale a 2 cajas y el tope son 6,
// así la línea del mínimo queda a la misma altura en todos los productos.
const MIN_BOXES = 2;
const MAX_BOXES = 6;
const MAX_SLOTS = 8;

export default function StockRack({ products, onMove }) {
  // Primero lo más urgente: menos existencias en relación con su mínimo
  const slots = [...products].sort((a, b) => level(a) - level(b)).slice(0, MAX_SLOTS);

  return (
    <ul className="rack" aria-label="Productos, del más urgente al más surtido">
      {slots.map((product) => (
        <li key={product.id} className="slot">
          {onMove ? (
            <button type="button" onClick={() => onMove(product)}>
              <SlotContent product={product} />
            </button>
          ) : (
            <div>
              <SlotContent product={product} />
            </div>
          )}
        </li>
      ))}
    </ul>
  );
}

function SlotContent({ product }) {
  const low = product.low_stock_alert;
  return (
    <>
      <span className={low ? "stack is-low" : "stack"} aria-hidden="true">
        {Array.from({ length: countBoxes(product) }, (_, index) => (
          <span key={index} className="box" style={{ "--order": index }} />
        ))}
      </span>
      <span className="slot-label">
        <strong>{product.stock}</strong>
        <span>{product.name}</span>
      </span>
    </>
  );
}

function level(product) {
  if (product.min_stock > 0) return product.stock / product.min_stock;
  return product.stock > 0 ? Infinity : 0;
}

function countBoxes(product) {
  if (product.stock === 0) return 0;
  const boxes = level(product) * MIN_BOXES;
  // En alerta nunca rebasa la línea; fuera de alerta siempre la rebasa
  if (product.low_stock_alert) return Math.max(1, Math.round(boxes));
  return Math.min(MAX_BOXES, Math.max(MIN_BOXES + 1, Math.ceil(boxes)));
}
