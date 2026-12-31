import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

globalThis.HTMLElement = class {};
globalThis.customElements = { get: () => undefined, define: () => {} };
globalThis.window = {};
const code = readFileSync(new URL("../custom_components/priospotter/www/priospotter-card.js", import.meta.url));
const { pause } = await import(`data:text/javascript;base64,${code.toString("base64")}`);

test("the end of a pause", () => {
  const now = new Date(2031, 0, 31, 11, 5);
  const end = (kind) => new Date(pause(kind, now));
  assert.equal(end("1") - now, 3600000);
  assert.deepEqual(end("evening"), new Date(2031, 0, 31, 18));
  assert.deepEqual(end("morning"), new Date(2031, 1, 1, 7));
  assert.deepEqual(end("week"), new Date(2031, 1, 7, 11, 5));
});
