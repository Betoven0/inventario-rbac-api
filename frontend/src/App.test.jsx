import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import { json, stubApi } from "./test/fakeApi.js";

async function openApp() {
  const { default: App } = await import("./App.jsx");
  render(<App />);
  await screen.findByText("LAP-HP-002");
  return userEvent.setup();
}
const button = (name) => screen.queryByRole("button", { name });
const link = (name) => screen.queryByRole("link", { name });

test("el Admin ve todas las acciones", async () => {
  stubApi();
  await openApp();
  expect(link("Bitácora")).not.toBeNull();
  expect(link("Usuarios")).not.toBeNull();
  expect(button("Agregar producto")).not.toBeNull();
  expect(button("Descargar CSV")).not.toBeNull();
  expect(button("Editar Laptop HP")).not.toBeNull();
});

test("el Operador puede mover pero no administrar", async () => {
  stubApi();
  const user = await openApp();
  await user.click(button("Operador"));
  await screen.findByText(/^Este rol puede ver el inventario, registrar/);
  await screen.findByRole("button", { name: "Mover Laptop HP" });
  expect(link("Bitácora")).not.toBeNull();
  expect(link("Usuarios")).toBeNull();
  expect(button("Agregar producto")).toBeNull();
  expect(button("Descargar CSV")).toBeNull();
  expect(button("Editar Laptop HP")).toBeNull();
});

test("el Visor solo consulta", async () => {
  stubApi();
  const user = await openApp();
  await user.click(button("Visor"));
  await screen.findByText("Este rol puede ver el inventario.");
  await screen.findByText("LAP-HP-002");
  expect(link("Bitácora")).toBeNull();
  expect(link("Usuarios")).toBeNull();
  expect(button("Mover Laptop HP")).toBeNull();
  expect(button("Editar Laptop HP")).toBeNull();
});

test("entrar otra vez con el mismo rol recupera una sesión vencida", async () => {
  const overrides = {};
  stubApi(overrides);
  const user = await openApp();

  overrides["/products"] = () => json({}, 401);
  await user.click(screen.getByLabelText("Solo por reponer"));
  await screen.findByText(/La sesión terminó/);

  delete overrides["/products"];
  await user.click(button("Admin"));
  await screen.findByText("LAP-HP-002");
  expect(screen.queryByText(/La sesión terminó/)).toBeNull();
});
