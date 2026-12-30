export default function FormActions({ label, busy, error, onClose }) {
  return (
    <>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="actions form-actions">
        <button type="button" className="button" onClick={onClose}>Cancelar</button>
        <button type="submit" className="button primary" disabled={busy}>
          {busy ? "Guardando…" : label}
        </button>
      </div>
    </>
  );
}
