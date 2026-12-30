// La barra llena equivale a 3 veces el mínimo. Así la marca del mínimo
// cae siempre en el mismo punto (1/3) y queda alineada en todas las filas.
const FULL_BAR = 3;

export default function StockBar({ stock, minStock, low }) {
  // Si el mínimo es 0 no se puede dividir: solo importa si hay o no hay
  const ratio = minStock > 0 ? stock / (minStock * FULL_BAR) : Number(stock > 0);
  const width = Math.min(ratio, 1) * 100;

  return (
    <div className={low ? "stock-bar is-low" : "stock-bar"} aria-hidden="true">
      <div className="stock-bar-fill" style={{ width: `${width}%` }} />
    </div>
  );
}
