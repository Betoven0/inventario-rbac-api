import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";

beforeEach(() => {
  sessionStorage.clear();
  window.location.hash = "";
  vi.resetModules(); // api.js guarda la sesión en memoria: cada prueba empieza sin ella
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
