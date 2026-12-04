import { afterEach, vi } from "vitest";
import { cleanup } from "@testing-library/react";
import { setKatexStrict } from "../src/rendering/katexRender";

setKatexStrict("error"); // ADR-0005: strict "error" in tests, "ignore" in the demo

// Newer Node versions ship an experimental global localStorage that shadows jsdom's; use a plain in-memory Storage so
// the privacy test can assert that the app never writes anything.
class MemoryStorage implements Storage {
  private m = new Map<string, string>();
  get length() {
    return this.m.size;
  }
  clear() {
    this.m.clear();
  }
  getItem(k: string) {
    return this.m.get(k) ?? null;
  }
  key(i: number) {
    return Array.from(this.m.keys())[i] ?? null;
  }
  removeItem(k: string) {
    this.m.delete(k);
  }
  setItem(k: string, v: string) {
    this.m.set(k, String(v));
  }
}
vi.stubGlobal("localStorage", new MemoryStorage());
vi.stubGlobal("sessionStorage", new MemoryStorage());

afterEach(() => cleanup());
