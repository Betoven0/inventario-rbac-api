import { render } from "@testing-library/react";
import { expect, test } from "vitest";
import { LAPTOP } from "../test/fakeApi.js";
import StockRack from "./StockRack.jsx";

// El mínimo se dibuja a la altura de 2 cajas
test.each([
  { stock: 0, min: 5, boxes: 0, caso: "agotado" },
  { stock: 1, min: 100, boxes: 1, caso: "casi agotado" },
  { stock: 5, min: 5, boxes: 2, caso: "justo en el mínimo" },
  { stock: 6, min: 5, boxes: 3, caso: "apenas sobre el mínimo" },
  { stock: 500, min: 5, boxes: 6, caso: "muy surtido" },
  { stock: 4, min: 0, boxes: 6, caso: "sin mínimo" },
])("$caso: $stock de $min dibuja $boxes cajas", ({ stock, min, boxes }) => {
  const product = { ...LAPTOP, stock, min_stock: min, low_stock_alert: stock <= min };
  const { container } = render(<StockRack products={[product]} />);
  expect(container.querySelectorAll(".box")).toHaveLength(boxes);
});
