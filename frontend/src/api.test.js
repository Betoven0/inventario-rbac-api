import { expect, test, vi } from "vitest";
import { json, stubApi } from "./test/fakeApi.js";

// Se importa dentro de cada prueba para que la sesión empiece vacía
const loadApi = () => import("./api.js");
const lastCall = (fetchMock) => {
  const [url, options] = fetchMock.mock.lastCall;
  return { url: new URL(url), options };
};

test("envía el token después de entrar", async () => {
  const fetchMock = stubApi();
  const api = await loadApi();
  await api.loginDemo("VIEWER");
  await api.getProducts();
  expect(lastCall(fetchMock).options.headers.Authorization).toBe("Bearer VIEWER");
});

test("solo envía los filtros que tienen valor", async () => {
  const fetchMock = stubApi();
  const api = await loadApi();
  await api.getProducts({ search: "hp", category: "", low_stock: null, offset: 0 });
  expect(lastCall(fetchMock).url.search).toBe("?search=hp&offset=0");
});

test("la bitácora y su CSV envían la zona horaria", async () => {
  const fetchMock = stubApi();
  URL.createObjectURL = vi.fn(() => "blob:prueba");
  URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  const api = await loadApi();

  await api.getAuditLogs({ date_from: "2026-12-30" });
  expect(lastCall(fetchMock).url.searchParams.get("tz")).toBe("America/Mexico_City");

  await api.downloadAuditLogs({ date_from: "2026-12-30" });
  const { url } = lastCall(fetchMock);
  expect(url.pathname).toBe("/api/v1/reports/audit-logs.csv");
  expect(url.searchParams.get("tz")).toBe("America/Mexico_City");
});

test("un 401 en el login muestra el mensaje de la API", async () => {
  stubApi({ "/auth/login": () => json({ detail: "Correo o contraseña incorrectos" }, 401) });
  const api = await loadApi();
  await expect(api.login("a@example.com", "mala")).rejects.toThrow("Correo o contraseña incorrectos");
});

test("un 401 en otra ruta avisa que la sesión terminó", async () => {
  stubApi({ "/products": () => json({ detail: "Token invalido" }, 401) });
  const api = await loadApi();
  await expect(api.getProducts()).rejects.toThrow("La sesión terminó");
});

test("un 422 indica qué campo está mal", async () => {
  stubApi({ "/products": () => json({ detail: [{ loc: ["body", "sku"] }] }, 422) });
  const api = await loadApi();
  await expect(api.createProduct({})).rejects.toThrow("Revisa estos datos: sku");
});
