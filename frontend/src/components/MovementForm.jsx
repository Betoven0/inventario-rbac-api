import { useState } from "react";
import { createMovement } from "../api.js";
import { useAction } from "../hooks.js";
import FormActions from "./FormActions.jsx";
import Modal from "./Modal.jsx";

const TYPES = {
  IN: { label: "Entrada", quantity: "Unidades que entran", submit: "Registrar entrada" },
  OUT: { label: "Salida", quantity: "Unidades que salen", submit: "Registrar salida" },
  ADJUST: { label: "Ajuste", quantity: "Unidades contadas", submit: "Registrar ajuste" },
};

export default function MovementForm({ product, canAdjust, onSaved, onClose }) {
  const [type, setType] = useState("IN");
  const [quantity, setQuantity] = useState("");
  const [reason, setReason] = useState("");
  const { run, busy, error } = useAction();

  const options = canAdjust ? ["IN", "OUT", "ADJUST"] : ["IN", "OUT"];
  const result = quantity === "" ? null : nextStock(type, product.stock, Number(quantity));

  function handleSubmit(event) {
    event.preventDefault(); // evita que el navegador recargue la página
    run(async () => {
      const log = await createMovement(product.id, {
        movement_type: type,
        quantity: Number(quantity),
        reason: reason.trim(),
      });
      onSaved(`Movimiento registrado: ${product.name} ahora tiene ${log.new_stock}`);
    });
  }

  return (
    <Modal title={product.name} onClose={onClose}>
      <form onSubmit={handleSubmit}>
        <fieldset className="options">
          <legend>Movimiento</legend>
          {options.map((value) => (
            <label key={value}>
              <input
                type="radio"
                name="type"
                checked={type === value}
                onChange={() => setType(value)}
              />
              {TYPES[value].label}
            </label>
          ))}
        </fieldset>
        <label className="field">
          {TYPES[type].quantity}
          <input
            type="number"
            required
            autoFocus
            step="1"
            min={type === "ADJUST" ? 0 : 1}
            value={quantity}
            onChange={(event) => setQuantity(event.target.value)}
          />
        </label>
        {/* Solo orienta: el límite real lo comprueba la API */}
        <p className="hint">
          {result === null && `Hay ${product.stock} en existencia.`}
          {result !== null && result >= 0 && `Pasará de ${product.stock} a ${result}.`}
          {result !== null && result < 0 && `No alcanza: solo hay ${product.stock}.`}
        </p>
        <label className="field">
          Motivo
          <input
            type="text"
            required
            minLength={3}
            maxLength={255}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
          />
        </label>
        <FormActions label={TYPES[type].submit} busy={busy} error={error} onClose={onClose} />
      </form>
    </Modal>
  );
}

function nextStock(type, stock, quantity) {
  if (type === "IN") return stock + quantity;
  if (type === "OUT") return stock - quantity;
  return quantity;
}
