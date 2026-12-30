import { useEffect, useState } from "react";

// Carga datos y los vuelve a pedir cuando cambia algo de `deps`
export function useLoad(load, deps) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    // Si los filtros cambian antes de que llegue la respuesta, la vieja se ignora
    let current = true;
    setState((previous) => ({ ...previous, loading: true }));
    load().then(
      (data) => current && setState({ data, error: null, loading: false }),
      (err) =>
        current && setState((previous) => ({ ...previous, error: err.message, loading: false })),
    );
    return () => {
      current = false;
    };
  }, [...deps, version]);

  return { ...state, reload: () => setVersion((number) => number + 1) };
}

// Ejecuta una acción (guardar, descargar) y controla la espera y el error
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function run(action) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return { run, busy, error };
}

// Sección actual guardada en la URL: "#bitacora/3" es { page: "bitacora", id: "3" }.
// Así funcionan el botón Atrás, recargar y compartir el enlace.
export function useRoute() {
  const [hash, setHash] = useState(window.location.hash);
  useEffect(() => {
    const update = () => setHash(window.location.hash);
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  const [page, id] = hash.slice(1).split("/");
  return { page, id };
}

// Pasa a true si `active` lleva más de `delay` ms
export function useSlow(active, delay = 4000) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    if (!active) return;
    const timer = setTimeout(() => setSlow(true), delay);
    return () => {
      clearTimeout(timer);
      setSlow(false);
    };
  }, [active, delay]);
  return slow;
}

// Espera a que el usuario deje de escribir para no pedir datos en cada tecla
export function useDebounced(value, delay = 300) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);
  return debounced;
}
