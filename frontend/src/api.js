// Único archivo que habla con la API. Los componentes solo usan estas funciones.
const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

// La sesión se guarda en sessionStorage: sobrevive a recargar la página,
// pero se borra al cerrar la pestaña. Forma: { token, demoRole }
const SESSION_KEY = "inventario.session";
let session = JSON.parse(sessionStorage.getItem(SESSION_KEY));

function saveSession(value) {
  session = value;
  if (value) {
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(value));
  } else {
    sessionStorage.removeItem(SESSION_KEY);
  }
}

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function send(path, options = {}) {
  const headers = { ...options.headers };
  if (session && !headers.Authorization) {
    headers.Authorization = `Bearer ${session.token}`;
  }

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers });
  } catch {
    throw new Error("No se pudo conectar con la API. Comprueba que esté encendida.");
  }

  // fetch no falla con un 403 o un 500: hay que revisarlo a mano
  if (!response.ok) {
    throw new ApiError(await readError(response, path), response.status);
  }
  return response;
}

async function getJson(path, options) {
  const response = await send(path, options);
  return response.json();
}

function sendJson(method, path, data) {
  return getJson(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

async function readError(response, path) {
  // En el login, un 401 significa contraseña incorrecta, no sesión vencida
  if (response.status === 401 && path !== "/auth/login") {
    return "La sesión terminó. Elige un rol o entra de nuevo con tu cuenta.";
  }
  const body = await response.json().catch(() => null);
  if (typeof body?.detail === "string") {
    return body.detail;
  }
  // Los errores 422 de FastAPI llegan como una lista, uno por campo
  if (Array.isArray(body?.detail)) {
    return `Revisa estos datos: ${body.detail.map((item) => item.loc.at(-1)).join(", ")}`;
  }
  return `La API respondió con el error ${response.status}`;
}

// { search: "hp", category: "" } se convierte en "?search=hp"
function toQuery(params = {}) {
  const filled = Object.entries(params).filter(([, value]) => value !== "" && value != null);
  const query = new URLSearchParams(filled).toString();
  return query ? `?${query}` : "";
}

// Sesión
async function openSession(accessToken, demoRole = null) {
  const user = await getJson("/auth/me", {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  saveSession({ token: accessToken, demoRole }); // solo cuando todo salió bien
  return { ...user, isDemo: demoRole !== null };
}

export async function loginDemo(role) {
  try {
    const data = await getJson(`/auth/demo-login/${role}`, { method: "POST" });
    return await openSession(data.access_token, role);
  } catch (err) {
    if (err.status === 404) {
      throw new Error("El modo demo está apagado. Entra con tu cuenta.");
    }
    throw err;
  }
}

export async function login(email, password) {
  // Este endpoint sigue el estándar OAuth2: recibe un formulario, no JSON,
  // y al correo lo llama "username"
  const data = await getJson("/auth/login", {
    method: "POST",
    body: new URLSearchParams({ username: email, password }),
  });
  return openSession(data.access_token);
}

export async function register(data) {
  await sendJson("POST", "/auth/register", data);
  return login(data.email, data.password);
}

export function logout() {
  saveSession(null);
}

// Al abrir la página: recupera la sesión guardada o entra a la demo
export async function restoreSession() {
  if (!session) return loginDemo("ADMIN");
  const { token, demoRole } = session;
  try {
    return await openSession(token, demoRole);
  } catch (err) {
    // Solo un 401 o 403 invalida la sesión; si falló la red, se conserva
    if (err.status !== 401 && err.status !== 403) throw err;
    saveSession(null);
    if (demoRole) return loginDemo(demoRole);
    throw err;
  }
}

// Productos y movimientos
export const getProducts = (filters) => getJson(`/products${toQuery(filters)}`);
export const getProduct = (id) => getJson(`/products/${id}`);
export const getCategories = () => getJson("/products/categories");
export const createProduct = (data) => sendJson("POST", "/products", data);
export const updateProduct = (id, data) => sendJson("PATCH", `/products/${id}`, data);
export const createMovement = (productId, data) =>
  sendJson("POST", `/products/${productId}/movements`, data);

// Bitácora y usuarios
// La zona horaria hace que "hoy" sea el día del usuario y no el de UTC
const withTimeZone = (filters) => ({
  ...filters,
  tz: Intl.DateTimeFormat().resolvedOptions().timeZone,
});
export const getAuditLogs = (filters) => getJson(`/audit-logs${toQuery(withTimeZone(filters))}`);
export const getUsers = (filters) => getJson(`/users${toQuery(filters)}`);
export const updateUserRole = (id, role) => sendJson("PATCH", `/users/${id}/role`, { role });
export const updateUserStatus = (id, isActive) =>
  sendJson("PATCH", `/users/${id}/status`, { is_active: isActive });

// Un enlace normal no puede enviar el token, por eso el CSV se descarga con fetch
export const downloadInventory = (filters) => downloadReport("inventory", filters);
export const downloadAuditLogs = (filters) => downloadReport("audit-logs", withTimeZone(filters));

async function downloadReport(name, filters) {
  const response = await send(`/reports/${name}.csv${toQuery(filters)}`);
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = `${name}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
