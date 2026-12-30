// Recibe la respuesta paginada de la API: { items, total, limit, offset }
export default function Pager({ page, onChange }) {
  const { items, total, limit, offset } = page;
  if (total <= limit && offset === 0) return null;

  return (
    <nav className="pager" aria-label="Páginas">
      <button
        type="button"
        className="button"
        disabled={offset === 0}
        onClick={() => onChange(Math.max(0, offset - limit))}
      >
        Anterior
      </button>
      <span>
        {items.length > 0 ? `${offset + 1} a ${offset + items.length} de ${total}` : `0 de ${total}`}
      </span>
      <button
        type="button"
        className="button"
        disabled={offset + limit >= total}
        onClick={() => onChange(offset + limit)}
      >
        Siguiente
      </button>
    </nav>
  );
}
