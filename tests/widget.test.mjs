import assert from "node:assert/strict";
import test from "node:test";
import { run } from "./scriptable.mjs";

const E = "sensor.anna_uberblick";
const row = (level, title, text = "") => ({ level, title, text });
const state = (important, info, id = E) => ({ entity_id: id, state: "x", attributes: { friendly_name: id, important, info } });
const keys = () => ({ "priospotter.url": "https://haus.example", "priospotter.token": "geheim", "priospotter.entity": E });
const ok = (body) => async () => ({ status: 200, body });
const FULL = state([row("alarm", "Wasser", "Küche"), row("warning", "Fenster offen"), row("today", "Gas bestellen")], [row("info", "Paket"), row("info", "Termin"), row("quiet", "2 Updates offen")]);

test("important first, the rest is counted", async () => {
  const { widget, asked } = await run({ family: "medium", keys: keys(), answer: ok(FULL) }), t = widget.texts;
  assert.equal(t[0], "Wichtig · 3"); assert.ok(t.includes("Wasser") && t.includes("Küche") && t.includes("Fenster offen"));
  assert.ok(t.indexOf("Gas bestellen") > 0 && t.indexOf("Gas bestellen") < t.indexOf("Paket"), "important before info");
  assert.equal(t.at(-1), "und 2 weitere");
  assert.deepEqual(asked, [{ url: `https://haus.example/api/states/${E}`, headers: { Authorization: "Bearer geheim" } }]);
});
test("all sizes work", async () => {
  for (const family of ["small", "medium", "large", "extraLarge", "accessoryInline", "accessoryCircular", "accessoryRectangular"])
    for (const data of [FULL, state([], []), state([], FULL.attributes.info)]) assert.ok((await run({ family, keys: keys(), answer: ok(data) })).widget.texts.length, family);
});
test("quiet", async () => assert.equal((await run({ family: "small", keys: keys(), answer: ok(state([], [])) })).widget.texts[0], "Alles ruhig"));
test("without a connection the last answer stays", async () => {
  const files = {}, fail = async () => { throw new Error("offline"); };
  assert.deepEqual((await run({ family: "medium", keys: keys(), files, answer: fail })).widget.texts, ["Keine Verbindung"]);
  await run({ family: "medium", keys: keys(), files, answer: ok(FULL) });
  for (const answer of [fail, async () => ({ status: 401, body: {} })]) { const t = (await run({ family: "medium", keys: keys(), files, answer })).widget.texts; assert.ok(t.some((x) => x.startsWith("Stand ")) && t.includes("Wasser")); }
  assert.ok(!JSON.stringify(files).includes("geheim"));
});
test("not set up yet", async () => assert.deepEqual((await run({ family: "small", keys: {}, answer: ok({}) })).widget.texts, ["Bitte einmal in Scriptable öffnen"]));
test("setup asks, tries and remembers", async () => {
  const k = {}, answer = async (url) => ({ status: 200, body: url.endsWith("/states") ? [state([], []), state([], [], "sensor.ben"), { entity_id: "sensor.x", attributes: {} }] : FULL });
  const { said } = await run({ family: null, keys: k, answer, dialog: ["https://haus.example/", "geheim", 1] });
  assert.deepEqual(k, { "priospotter.url": "https://haus.example", "priospotter.token": "geheim", "priospotter.entity": "sensor.ben" }); assert.ok(said.includes("sensor.ben"));
});
test("a wrong token is not kept", async () => {
  const k = {}; await run({ family: null, keys: k, answer: async () => ({ status: 401, body: {} }), dialog: ["https://haus.example", "falsch"] });
  assert.ok(!("priospotter.token" in k));
});
test("English", async () => assert.equal((await run({ family: "medium", language: "en", keys: keys(), answer: ok(FULL) })).widget.texts[0], "Important · 3"));
