/* A tiny stand-in for the app Scriptable. Runs the real widget script and turns it into HTML. */
import { readFileSync } from "node:fs";

const code = readFileSync(new URL("../docs/widget/PrioSpotter.js", import.meta.url), "utf8");
const AsyncFunction = (async () => {}).constructor;

class Color { constructor(hex) { this.hex = hex; } static white() { return new Color("#ffffff"); } }
class Font { constructor(size, weight) { Object.assign(this, { size, weight }); } static systemFont(s) { return new Font(s, 400); } static semiboldSystemFont(s) { return new Font(s, 600); } }
class LinearGradient {}
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
class Stack {
  constructor(vertical = false) { this.v = vertical; this.items = []; this.spacing = 0; }
  addText(text) { const t = { text, centerAlignText() { this.center = true; } }; this.items.push(t); return t; }
  addStack() { const s = new Stack(); this.items.push(s); return s; }
  addSpacer(size) { this.items.push({ spacer: true, size }); }
  layoutVertically() { this.v = true; } centerAlignContent() { this.center = true; }
  setPadding(...p) { this.padding = p; }
  get texts() { return this.items.flatMap((i) => (i instanceof Stack ? i.texts : i.text ? [i.text] : [])); }
  html(extra = "") {
    const inner = this.items.map((i) => {
      if (i instanceof Stack) return i.html();
      if (i.spacer) return `<div style="flex:${i.size ? `0 0 ${i.size}px` : "1 1 0"}"></div>`;
      return `<div style="font:${i.font.weight} ${i.font.size}px/1.2 -apple-system,Inter,sans-serif;color:${i.textColor.hex};${i.center ? "text-align:center;" : ""}overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:${i.lineLimit || 9};flex:0 0 auto;max-width:100%">${esc(i.text)}</div>`;
    }).join("");
    return `<div style="display:flex;min-width:0;flex-direction:${this.v ? "column" : "row"};${this.center ? "align-items:center;" : ""}gap:${this.spacing}px;${extra}">${inner}</div>`;
  }
}
class ListWidget extends Stack { constructor() { super(true); } async presentLarge() { this.shown = true; } }

/* family: size of the widget, or null when the script is opened in the app */
export async function run({ family, language = "de", answer, keys, files = {}, dialog = [], parameter = null }) {
  let widget = null; const asked = []; const said = [];
  class Request {
    constructor(url) { this.url = url; }
    async loadJSON() { asked.push({ url: this.url, headers: this.headers }); const r = await answer(this.url); this.response = { statusCode: r.status }; return r.body; }
  }
  class Alert {
    constructor() { this.fields = []; this.actions = []; }
    addTextField(_, v) { this.fields.push(v); } addSecureTextField(v) { this.fields.push(v); }
    addAction(a) { this.actions.push(a); } addCancelAction() {}
    async presentAlert() { said.push(this.title || this.message); if (!this.fields.length && this.actions.length === 1) return 0; const next = dialog.shift(); if (typeof next === "string") { this.fields[0] = next; return 0; } return next ?? -1; }
    async presentSheet() { said.push(...this.actions); return dialog.shift() ?? -1; }
    textFieldValue(i) { return this.fields[i]; }
  }
  const app = {
    Device: { language: () => language }, Color, Font, LinearGradient, ListWidget, Request, Alert,
    Keychain: { contains: (k) => k in keys, get: (k) => keys[k], set: (k, v) => { keys[k] = v; }, remove: (k) => { delete keys[k]; } },
    FileManager: { local: () => ({ joinPath: (a, b) => `${a}/${b}`, cacheDirectory: () => "c", fileExists: (f) => f in files, readString: (f) => files[f], writeString: (f, x) => { files[f] = x; } }) },
    args: { widgetParameter: parameter }, config: { runsInWidget: Boolean(family) && !family.startsWith("accessory"), runsInAccessoryWidget: Boolean(family?.startsWith("accessory")), widgetFamily: family },
    Script: { setWidget: (w) => { widget = w; }, complete() {} },
  };
  await new AsyncFunction(...Object.keys(app), code)(...Object.values(app));
  return { widget, asked, said };
}
