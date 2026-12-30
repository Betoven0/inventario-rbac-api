import { useState } from "react";
import { login, register } from "../api.js";
import { useAction } from "../hooks.js";

export default function AccessView({ onEnter }) {
  const [isNew, setIsNew] = useState(false);
  // key: al cambiar de formulario se limpian los campos y el error anterior
  return (
    <AccessForm
      key={String(isNew)}
      isNew={isNew}
      onToggle={() => setIsNew(!isNew)}
      onEnter={onEnter}
    />
  );
}

function AccessForm({ isNew, onToggle, onEnter }) {
  const { run, busy, error } = useAction();

  function handleSubmit(event) {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget));
    run(async () => {
      const user = isNew
        ? await register({ ...form, full_name: form.full_name.trim() || null })
        : await login(form.email, form.password);
      onEnter(user);
    });
  }

  return (
    <section className="access">
      <h2>{isNew ? "Crear cuenta" : "Entrar con tu cuenta"}</h2>
      <p>
        {isNew
          ? "Las cuentas nuevas empiezan como Visor. Un Admin puede cambiar el rol después."
          : "Para solo explorar la demo, elige un rol arriba."}
      </p>
      <form onSubmit={handleSubmit}>
        {isNew && (
          <>
            <p className="warning">
              Esta demo es pública: otros visitantes pueden ver tu nombre y correo. Usa datos
              inventados y una contraseña que no uses en otro sitio.
            </p>
            <label className="field">
              Nombre (opcional)
              <input name="full_name" maxLength={150} autoComplete="name" />
            </label>
          </>
        )}
        <label className="field">
          Correo
          <input name="email" type="email" required autoComplete="username" />
        </label>
        <label className="field">
          Contraseña
          <input
            name="password"
            type="password"
            required
            minLength={isNew ? 8 : undefined}
            maxLength={72}
            autoComplete={isNew ? "new-password" : "current-password"}
          />
        </label>
        {isNew && <p className="hint">Mínimo 8 caracteres.</p>}
        {error && <p className="error" role="alert">{error}</p>}
        <div className="actions">
          <button type="submit" className="button primary" disabled={busy}>
            {isNew ? "Crear cuenta" : "Entrar"}
          </button>
          <button type="button" className="button" onClick={onToggle}>
            {isNew ? "Ya tengo cuenta" : "No tengo cuenta"}
          </button>
        </div>
      </form>
    </section>
  );
}
