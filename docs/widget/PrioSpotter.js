// PrioSpotter-Widget für die kostenlose App „Scriptable“ (iPhone und iPad)
// Oben steht, was wichtig ist, darunter klein, was nur gut zu wissen ist.
// Beim ersten Start in der App fragt das Skript nach Adresse und Zugangsschlüssel.
// Beides bleibt im Schlüsselbund deines Geräts und wird nur an dein Home Assistant geschickt.
// Anleitung: https://github.com/Piiisler/PrioSpotter#widget

const DASHBOARD = ""; // Freiwillig: welche Seite beim Antippen aufgeht, zum Beispiel "/lovelace/0"

const DE = Device.language().startsWith("de");
const T = DE
  ? { calm: "Alles ruhig", important: "Wichtig", info: "Gut zu wissen", more: (n) => `und ${n} weitere`, at: "Stand", offline: "Keine Verbindung", setup: "Bitte einmal in Scriptable öffnen", url: "Adresse von Home Assistant", urlHint: "So, wie du sie auch unterwegs erreichst, zum Beispiel https://haus.example", token: "Zugangsschlüssel", tokenHint: "In Home Assistant: dein Profil, Sicherheit, Langlebige Zugriffstokens", next: "Weiter", cancel: "Abbrechen", which: "Welche Liste?", none: "Verbunden, aber PrioSpotter wurde nicht gefunden.", bad: "Das hat nicht geklappt. Bitte Adresse und Zugangsschlüssel prüfen.", again: "Neu einrichten", show: "Vorschau", start: "PrioSpotter-Widget" }
  : { calm: "All quiet", important: "Important", info: "Good to know", more: (n) => `and ${n} more`, at: "As of", offline: "No connection", setup: "Please open once in Scriptable", url: "Address of Home Assistant", urlHint: "The one that also works away from home, for example https://home.example", token: "Access token", tokenHint: "In Home Assistant: your profile, security, long-lived access tokens", next: "Next", cancel: "Cancel", which: "Which list?", none: "Connected, but PrioSpotter was not found.", bad: "That did not work. Please check address and token.", again: "Set up again", show: "Preview", start: "PrioSpotter widget" };

const COLOR = { alarm: "#ff5d6c", warning: "#ff9f0a", today: "#ffd60a", info: "#5b9dff", quiet: "#8e8e93" };
const KEY = (x) => `priospotter.${x}`;
const read = (x) => (Keychain.contains(KEY(x)) ? Keychain.get(KEY(x)) : null);
const files = FileManager.local();
const cache = files.joinPath(files.cacheDirectory(), "priospotter.json");

async function ask(path) {
  const r = new Request(`${read("url")}/api/${path}`);
  r.headers = { Authorization: `Bearer ${read("token")}` };
  r.timeoutInterval = 10;
  const answer = await r.loadJSON();
  if (r.response.statusCode !== 200) throw new Error(String(r.response.statusCode));
  return answer;
}

// The last answer stays visible while the phone has no connection
async function load(entity) {
  try {
    const s = await ask(`states/${entity}`);
    const data = { entity, at: Date.now(), state: s.state, important: s.attributes.important || [], info: s.attributes.info || [] };
    files.writeString(cache, JSON.stringify(data));
    return data;
  } catch (e) {
    if (files.fileExists(cache)) {
      const old = JSON.parse(files.readString(cache));
      if (old.entity === entity) return { ...old, offline: true };
    }
    return null;
  }
}

function line(box, text, size, color, bold = false, lines = 1) {
  const t = box.addText(text);
  t.font = bold ? Font.semiboldSystemFont(size) : Font.systemFont(size);
  t.textColor = color; t.lineLimit = lines; t.minimumScaleFactor = 0.85;
  return t;
}

function row(box, x, big, small) {
  const s = box.addStack(); s.centerAlignContent(); s.spacing = 7;
  const dot = s.addText("●"); dot.font = Font.systemFont(big ? 11 : 8); dot.textColor = new Color(COLOR[x.level] || COLOR.info);
  const c = s.addStack(); c.layoutVertically();
  line(c, x.title, big ? 14 : 12, big ? Color.white() : new Color("#c9ced8"), big, small ? 2 : 1);
  if (big && x.text && !small) line(c, x.text, 11, new Color("#a5adbb"));
  s.addSpacer();
}

function build(data, family) {
  const w = new ListWidget();
  if (DASHBOARD) w.url = `homeassistant://navigate${DASHBOARD}`; else w.url = "homeassistant://";
  w.refreshAfterDate = new Date(Date.now() + 15 * 60000);
  const lock = family.startsWith("accessory");
  if (!lock) { const g = new LinearGradient(); g.colors = [new Color("#1d2a4d"), new Color("#111827")]; g.locations = [0, 1]; w.backgroundGradient = g; w.setPadding(14, 15, 12, 15); }
  if (!data) { line(w, read("token") ? T.offline : T.setup, lock ? 12 : 14, Color.white(), true, 3); return w; }
  const n = data.important.length, top = data.important[0];

  if (family === "accessoryInline") { line(w, top ? `${n > 1 ? `${n} · ` : ""}${top.title}` : T.calm, 12, Color.white()); return w; }
  if (family === "accessoryCircular") {
    w.addAccessoryWidgetBackground = true;
    const t = line(w, n ? String(n) : "✓", 24, Color.white(), true); t.centerAlignText(); return w;
  }
  if (family === "accessoryRectangular") {
    if (!top) { line(w, T.calm, 14, Color.white(), true); if (data.info[0]) line(w, data.info[0].title, 12, Color.white(), false, 2); return w; }
    line(w, n > 1 ? `${T.important} · ${n}` : T.important, 12, Color.white());
    for (const x of data.important.slice(0, 2)) line(w, x.title, 14, Color.white(), true);
    return w;
  }

  // How many large lines and how many small ones below
  const small = family === "small", many = { small: [2, 0], medium: [2, 2], large: [5, 4], extraLarge: [6, 5] }[family] || [2, 2];
  const head = w.addStack(); head.centerAlignContent();
  line(head, n ? `${T.important} · ${n}` : T.calm, 12, new Color(n ? COLOR[top.level] : "#30d158"), true);
  head.addSpacer();
  const at = new Date(data.at), clock = `${at.getHours()}:${String(at.getMinutes()).padStart(2, "0")}`;
  if (!small || data.offline) line(head, data.offline ? `${T.at} ${clock}` : clock, 10, new Color(data.offline ? COLOR.warning : "#8b93a3"));
  w.addSpacer(7);
  const upper = data.important.slice(0, many[0]); let room = n ? many[1] + many[0] - upper.length : small ? 4 : many[0] + many[1];
  upper.forEach((x, i) => { if (i) w.addSpacer(6); row(w, x, true, small); });
  // What is important and did not fit comes before everything else
  const others = data.important.slice(many[0], many[0] + room); room -= others.length;
  const infos = data.info.slice(0, room);
  if (others.length) w.addSpacer(7);
  others.forEach((x, i) => { if (i) w.addSpacer(3); row(w, x, false); });
  if (infos.length && n) { w.addSpacer(8); if (family.endsWith("arge")) { line(w, T.info, 11, new Color("#8b93a3"), true); w.addSpacer(4); } }
  infos.forEach((x, i) => { if (i) w.addSpacer(3); row(w, x, false, small); });
  w.addSpacer();
  const rest = n + data.info.length - upper.length - others.length - infos.length;
  if (rest > 0 && !small) line(w, T.more(rest), 10, new Color("#8b93a3"));
  return w;
}

async function prompt(title, message, secret) {
  const a = new Alert(); a.title = title; a.message = message;
  if (secret) a.addSecureTextField(""); else a.addTextField("https://", read("url") || "");
  a.addAction(T.next); a.addCancelAction(T.cancel);
  return (await a.presentAlert()) === 0 ? a.textFieldValue(0).trim() : null;
}

async function tell(text) { const a = new Alert(); a.message = text; a.addAction("OK"); await a.presentAlert(); }

async function setup() {
  const url = await prompt(T.url, T.urlHint, false); if (!url) return false;
  const token = await prompt(T.token, T.tokenHint, true); if (!token) return false;
  Keychain.set(KEY("url"), url.replace(/\/+$/, "")); Keychain.set(KEY("token"), token);
  let all;
  try { all = await ask("states"); } catch (e) { Keychain.remove(KEY("token")); await tell(T.bad); return false; }
  const found = all.filter((s) => s.entity_id.startsWith("sensor.") && Array.isArray(s.attributes.important) && Array.isArray(s.attributes.info));
  if (!found.length) { await tell(T.none); return false; }
  let pick = 0;
  if (found.length > 1) {
    const a = new Alert(); a.title = T.which;
    for (const s of found) a.addAction(s.attributes.friendly_name || s.entity_id);
    pick = await a.presentSheet(); if (pick < 0) return false;
  }
  Keychain.set(KEY("entity"), found[pick].entity_id);
  return true;
}

// Another list for a second widget: write its sensor into the parameter of the widget
const wanted = () => (args.widgetParameter || "").trim() || read("entity");

if (config.runsInWidget || config.runsInAccessoryWidget) {
  const entity = wanted();
  Script.setWidget(build(entity && read("token") ? await load(entity) : null, config.widgetFamily || "medium"));
} else {
  let ready = Boolean(read("token") && read("entity"));
  if (ready) {
    const a = new Alert(); a.title = T.start; a.addAction(T.show); a.addAction(T.again); a.addCancelAction(T.cancel);
    const x = await a.presentAlert();
    if (x === 1) ready = await setup(); else if (x < 0) ready = false;
  } else ready = await setup();
  if (ready) await build(await load(wanted()), "large").presentLarge();
}
Script.complete();
