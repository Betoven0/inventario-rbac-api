import { vi } from "vitest";

const PERMISSIONS = {
  ADMIN: [
    "audit:read",
    "product:read",
    "product:write",
    "report:export",
    "stock:adjust",
    "stock:move",
    "user:manage",
  ],
  OPERATOR: ["audit:read", "product:read", "stock:move"],
  VIEWER: ["product:read"],
};

export const LAPTOP = {
  id: 2,
  sku: "LAP-HP-002",
  name: "Laptop HP",
  category: "Computo",
  unit_price: 16499,
  stock: 3,
  min_stock: 5,
  low_stock_alert: true,
};

export const json = (body, status = 200) => Response.json(body, { status });
const page = (items) => json({ items, total: items.length, limit: 20, offset: 0 });

// Sustituye a fetch: responde como la API sin necesidad de encenderla.
// `overrides` permite cambiar una ruta: { "/products": () => json({}, 401) }
export function stubApi(overrides = {}) {
  const fetchMock = vi.fn(async (input, options = {}) => {
    const path = new URL(input).pathname.replace("/api/v1", "");
    if (overrides[path]) return overrides[path](options);
    if (path.startsWith("/auth/demo-login/")) {
      return json({ access_token: path.split("/").at(-1) });
    }
    if (path === "/auth/me") {
      const role = options.headers.Authorization.replace("Bearer ", "");
      return json({ id: 1, email: "demo@example.com", role, permissions: PERMISSIONS[role] });
    }
    if (path === "/products/categories") return json(["Computo"]);
    if (path === "/products") return page([LAPTOP]);
    return page([]);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}
