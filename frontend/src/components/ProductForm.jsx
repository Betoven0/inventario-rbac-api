import { createProduct, updateProduct } from "../api.js";
import { useAction } from "../hooks.js";
import FormActions from "./FormActions.jsx";
import Modal from "./Modal.jsx";

// Sin `product` crea uno nuevo; con `product` edita el existente
export default function ProductForm({ product, categories, onSaved, onClose }) {
  const { run, busy, error } = useAction();
  const isNew = !product;

  function handleSubmit(event) {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget));
    const data = {
      name: form.name.trim(),
      category: form.category.trim(),
      unit_price: form.unit_price,
      min_stock: Number(form.min_stock),
    };

    run(async () => {
      if (isNew) {
        await createProduct({
          ...data,
          sku: form.sku.trim(),
          initial_stock: Number(form.initial_stock),
        });
      } else {
        await updateProduct(product.id, data);
      }
      onSaved(`Producto guardado: ${data.name}`);
    });
  }

  return (
    <Modal title={isNew ? "Agregar producto" : "Editar producto"} onClose={onClose}>
      <form onSubmit={handleSubmit}>
        {isNew && (
          <label className="field">
            SKU
            <input name="sku" required minLength={3} maxLength={50} />
          </label>
        )}
        <label className="field">
          Nombre
          <input name="name" required minLength={2} maxLength={150} defaultValue={product?.name} />
        </label>
        <label className="field">
          Categoría
          <input
            name="category"
            required
            minLength={2}
            maxLength={80}
            list="categories"
            defaultValue={product?.category}
          />
          <datalist id="categories">
            {categories.map((name) => (
              <option key={name} value={name} />
            ))}
          </datalist>
        </label>
        <div className="field-row">
          <label className="field">
            Precio
            <input
              name="unit_price"
              type="number"
              required
              min="0.01"
              max="99999999.99"
              step="0.01"
              defaultValue={product?.unit_price}
            />
          </label>
          <label className="field">
            Stock mínimo
            <input
              name="min_stock"
              type="number"
              required
              min="0"
              step="1"
              defaultValue={product?.min_stock ?? 5}
            />
          </label>
          {isNew && (
            <label className="field">
              Stock inicial
              <input name="initial_stock" type="number" required min="0" step="1" defaultValue={0} />
            </label>
          )}
        </div>
        {!isNew && <p className="hint">Las existencias se cambian con un movimiento.</p>}
        <FormActions label="Guardar producto" busy={busy} error={error} onClose={onClose} />
      </form>
    </Modal>
  );
}
