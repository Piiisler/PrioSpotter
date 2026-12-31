/* PrioSpotter card: what matters right now, and below it what is good to know.
 * type: custom:priospotter-card
 * Optional: title, list (name of the person, only needed with more than one list), infos: open | closed | hidden */
const TEXT = {
  de: {
    important: "Wichtig", info: "Gut zu wissen", calm: "Alles ruhig", calmNote: "Gerade musst du dich um nichts kümmern.", noInfo: "Keine Infos.", setup: "PrioSpotter ist noch nicht eingerichtet oder startet gerade.",
    done: "Erledigt", later: "Später erinnern", hours: (n) => `${n} Std.`, evening: "Heute 18 Uhr", morning: "Morgen 7 Uhr", week: "In einer Woche", hidden: (n) => (n === 1 ? "1 ausgeblendet" : `${n} ausgeblendet`), show: "Wieder zeigen", cancel: "Abbrechen",
    since: "seit", failed: "Das hat nicht geklappt.", gone: "Der Eintrag ist schon weg.", tell: "Einstellungen",
  },
  en: {
    important: "Important", info: "Good to know", calm: "All quiet", calmNote: "Nothing needs your attention right now.", noInfo: "No infos.", setup: "PrioSpotter is not set up yet or still starting.",
    done: "Done", later: "Remind me later", hours: (n) => `${n} h`, evening: "Today 6 pm", morning: "Tomorrow 7 am", week: "In a week", hidden: (n) => `${n} hidden`, show: "Show again", cancel: "Cancel",
    since: "since", failed: "That did not work.", gone: "The entry is already gone.", tell: "Settings",
  },
};
const COLOR = { alarm: "#ff5d6c", warning: "#ff9f0a", today: "#ffd60a", info: "#3f8cff", quiet: "#8e8e93" };
const ICON = { tasks: "mdi:checkbox-marked-circle-outline", notices: "mdi:bell-outline", repairs: "mdi:wrench-outline", updates: "mdi:package-up", openings: "mdi:window-open-variant", lights: "mdi:lightbulb-on-outline", calendars: "mdi:calendar", parcels: "mdi:package-variant-closed", rules: "mdi:tune-variant" };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const CSS = `
:host{display:block;container-type:inline-size;--line:var(--divider-color,rgba(127,127,127,.3));--dim:var(--secondary-text-color,#a5a5aa);--fill:rgba(127,127,127,.14)}
*{box-sizing:border-box}ha-card{overflow:hidden;font-size:14px;line-height:1.35}
button{font:inherit;color:inherit;background:none;border:0;padding:0;margin:0;cursor:pointer;text-align:left;-webkit-tap-highlight-color:transparent}
button:focus-visible{outline:2px solid var(--primary-color,#0091ff);outline-offset:2px}
.kopf{display:flex;align-items:center;gap:12px;padding:14px 16px;border-bottom:1px solid var(--line)}.kopf .t{flex:1;min-width:0}.kopf b{display:block;font-size:1.05rem}.kopf svg{width:38px;height:38px;flex:none}.dim{color:var(--dim);font-size:.86rem}
.pill{border:1px solid var(--line);border-radius:999px;min-height:36px;padding:0 14px;font-weight:600;font-size:.86rem;white-space:nowrap;display:inline-flex;align-items:center}.pill[aria-pressed=true]{background:var(--fill);border-color:var(--dim)}
.wahl{display:flex;flex-wrap:wrap;gap:8px;padding:14px 16px 0}
.g{display:flex;align-items:center;gap:8px;width:100%;padding:14px 16px 4px;font-weight:600;font-size:.92rem}.g i{font-style:normal;color:var(--dim);font-weight:400;flex:1}.g ha-icon{color:var(--dim);--mdc-icon-size:20px}
.z{display:flex;align-items:center;gap:6px;margin:0 10px 0 8px;padding:4px 0;border-top:1px solid var(--line)}.z.e{border-top:0}
.k{width:40px;height:44px;display:grid;place-items:center;flex:none;border-radius:50%}.k u{width:22px;height:22px;border-radius:50%;border:2px solid var(--c);display:grid;place-items:center;text-decoration:none}.k:hover u,.k:active u{background:var(--c)}.k ha-icon{color:var(--dim);--mdc-icon-size:21px}
.m{flex:1;min-width:0;display:flex;align-items:center;gap:10px;min-height:44px}.m>ha-icon{color:var(--c);--mdc-icon-size:21px;flex:none}.m b{display:block;font-weight:600;overflow-wrap:anywhere}.m span{display:block;color:var(--dim);font-size:.86rem;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.w .m b{font-size:1.02rem}.i .m b{font-weight:500}
.s{display:flex;flex-wrap:wrap;gap:8px;padding:4px 16px 12px 54px}
.ruhe{display:flex;align-items:center;gap:14px;padding:18px 16px 10px}.ruhe ha-icon{color:#30d158;--mdc-icon-size:34px}.ruhe b{display:block;font-size:1.05rem}
.leer{padding:26px 18px;text-align:center;color:var(--dim)}.fuss{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:10px 16px 14px;color:var(--dim);font-size:.86rem}.fuss button{color:var(--primary-color,#0091ff);font-weight:600;min-height:36px}
.fehl{margin:12px 16px 0;padding:10px 14px;border-radius:10px;border:1px solid #ff5d6c;color:#ff5d6c}.ab{height:12px}`;
const LOGO = `<svg aria-hidden="true" viewBox="0 0 512 512"><rect width="512" height="512" rx="112" fill="#fff"/><rect x="10" y="10" width="492" height="492" rx="104" fill="none" stroke="#dfe5ec" stroke-width="8"/><rect x="70" y="84" width="136" height="136" rx="32" fill="#2456d6"/><path d="M138 104l48 40v50a10 10 0 0 1-10 10h-76a10 10 0 0 1-10-10v-50z" fill="#fff"/><g fill="none" stroke="#2456d6" stroke-width="10" stroke-linecap="round"><path d="M112 162q26 -24 52 0"/><path d="M124 176q14 -12 28 0"/></g><circle cx="138" cy="190" r="7" fill="#2456d6"/><path d="M112 216v88a26 26 0 0 0 26 26h96" fill="none" stroke="#2456d6" stroke-width="24"/><rect x="216" y="236" width="12" height="34" rx="6" fill="#2456d6"/><rect x="216" y="282" width="12" height="34" rx="6" fill="#2456d6"/><rect x="418" y="258" width="12" height="52" rx="6" fill="#2456d6"/><rect x="222" y="178" width="202" height="268" rx="46" fill="#2456d6"/><rect x="237" y="193" width="172" height="238" rx="33" fill="#e9effc"/><circle cx="323" cy="212" r="7" fill="#2456d6"/><rect x="253" y="230" width="140" height="124" rx="22" fill="#2456d6"/><circle cx="275" cy="256" r="9" fill="#ffc233"/><rect x="292" y="247" width="82" height="18" rx="9" fill="#ffc233"/><circle cx="275" cy="292" r="8" fill="#a9c0f3"/><rect x="292" y="285" width="66" height="14" rx="7" fill="#a9c0f3"/><circle cx="275" cy="324" r="8" fill="#a9c0f3"/><rect x="292" y="317" width="48" height="14" rx="7" fill="#a9c0f3"/><rect x="253" y="366" width="64" height="48" rx="16" fill="#2456d6"/><rect x="329" y="366" width="64" height="48" rx="16" fill="#2456d6"/><path d="M332 116l30 34 58-62" fill="none" stroke="#19a974" stroke-width="32" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

/* The end of a pause as an ISO string */
export function pause(kind, now = new Date()) {
  const d = new Date(now);
  if (kind === "evening") d.setHours(18, 0, 0, 0);
  else if (kind === "morning") { d.setDate(d.getDate() + 1); d.setHours(7, 0, 0, 0); }
  else if (kind === "week") d.setDate(d.getDate() + 7);
  else d.setTime(d.getTime() + Number(kind) * 3600000);
  return d.toISOString();
}

class PrioSpotterCard extends HTMLElement {
  static getStubConfig() { return {}; }
  setConfig(config) {
    this._c = config || {}; this._list = this._c.list; this._open = this._c.infos !== "closed"; this._snooze = null; this._busy = new Set();
    if (!this.shadowRoot) { this.attachShadow({ mode: "open" }); this.shadowRoot.addEventListener("click", (e) => this._click(e)); }
    if (this._sub) this._again(); else this._start();
  }
  set hass(h) { this._h = h; this._start(); }
  connectedCallback() { this._start(); }
  disconnectedCallback() { this._drop()?.then((off) => off()).catch(() => {}); }
  getCardSize() { return 6; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

  _ready = () => { this._drop(); this._start(); };
  _drop() { clearTimeout(this._timer); this._link?.removeEventListener?.("ready", this._ready); this._link = null; const s = this._sub; this._sub = null; return s; }
  _again() { this._drop()?.then((off) => off()).catch(() => {}); this._start(); }
  _start() {
    if (this._sub || !this._h || !this._c || !this.isConnected) return;
    const sub = (this._sub = this._h.connection.subscribeMessage((d) => { if (this._sub === sub) { this._d = d; this._busy.clear(); this._draw(); } }, { type: "priospotter/subscribe", ...(this._list && { list: this._list }) }, { resubscribe: false }));
    this._link = this._h.connection; this._link.addEventListener?.("ready", this._ready);
    sub.catch(() => { if (this._sub !== sub) return; this._drop(); if (!this._d) this._draw(); this._timer = setTimeout(() => this._start(), 10000); });
  }
  get _lang() { return this._h?.locale?.language || this._h?.language || "en"; }
  get _t() { return TEXT[this._lang.slice(0, 2)] || TEXT.en; }

  _row(x, first) {
    const t = this._t, id = esc(x.uid), open = this._snooze === x.uid, late = new Date().getHours() >= 17;
    return `<div class="z${first ? " e" : ""}" style="--c:${COLOR[x.level]}${this._busy.has(x.uid) ? ";opacity:.4" : ""}">
      <button class="k" data-do="done" data-v="${id}" aria-label="${t.done}: ${esc(x.title)}" title="${t.done}"><u></u></button>
      <button class="m" data-do="info" data-v="${esc(x.entity)}"><ha-icon icon="${ICON[x.source] || "mdi:circle-small"}"></ha-icon><div><b>${esc(x.title)}</b>${x.text ? `<span>${esc(x.text)}</span>` : ""}</div></button>
      <button class="k" data-do="later" data-v="${id}" aria-expanded="${open}" aria-label="${t.later}: ${esc(x.title)}" title="${t.later}"><ha-icon icon="mdi:clock-outline"></ha-icon></button></div>
      ${open ? `<div class="s">${[[1, t.hours(1)], [3, t.hours(3)], ...(late ? [] : [["evening", t.evening]]), ["morning", t.morning], ["week", t.week]].map(([k, n]) => `<button class="pill" data-do="snooze" data-v="${k}">${n}</button>`).join("")}</div>` : ""}`;
  }
  _draw() {
    if (!this.shadowRoot || !this._c) return;
    const d = this._d, t = this._t;
    if (!d?.list) return this._html(`<div class="leer">${t.setup}</div>`);
    const some = d.important, rest = d.info, off = this._c.infos === "hidden";
    const head = `<div class="kopf">${LOGO}<div class="t"><b>${esc(this._c.title || "PrioSpotter")}</b><span class="dim">${esc(d.name)}</span></div></div>`;
    const who = d.lists.length > 1 && !this._c.list ? `<div class="wahl">${d.lists.map((l) => `<button class="pill" data-do="list" data-v="${esc(l.id)}" aria-pressed="${l.id === d.list}">${esc(l.name)}</button>`).join("")}</div>` : "";
    const top = some.length ? `<div class="g">${t.important}<i>${some.length}</i></div><div class="w">${some.map((x, i) => this._row(x, !i)).join("")}</div>` : `<div class="ruhe"><ha-icon icon="mdi:check-circle-outline"></ha-icon><div><b>${t.calm}</b><span class="dim">${t.calmNote}</span></div></div>`;
    const more = off || !rest.length ? "" : `<button class="g" data-do="fold" aria-expanded="${this._open}">${t.info}<i>${rest.length}</i><ha-icon icon="mdi:chevron-${this._open ? "up" : "down"}"></ha-icon></button>${this._open ? `<div class="i">${rest.map((x, i) => this._row(x, !i)).join("")}</div>` : ""}`;
    const foot = d.hidden ? `<div class="fuss"><span>${t.hidden(d.hidden)}</span><button data-do="restore">${t.show}</button></div>` : `<div class="ab"></div>`;
    this._html(head + who + (this._oops ? `<div class="fehl" role="alert">${esc(this._oops)}</div>` : "") + top + more + foot);
  }
  _html(body) { this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card>${body}</ha-card>`; }

  _click(e) {
    const b = e.target.closest?.("[data-do]"); if (!b) return;
    const v = b.dataset.v; this._oops = null;
    switch (b.dataset.do) {
      case "done": return this._send("done", v, {});
      case "snooze": return this._send("snooze", this._snooze, { until: pause(v) });
      case "restore": return this._send("restore", null, {});
      case "later": this._snooze = this._snooze === v ? null : v; break;
      case "fold": this._open = !this._open; break;
      case "list": this._list = v; this._snooze = null; return this._again();
      case "info": if (v) this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: v } })); return;
    }
    this._draw();
  }
  async _send(type, uid, data) {
    if (uid) { if (this._busy.has(uid)) return; this._busy.add(uid); this._snooze = null; this._draw(); }
    try { await this._h.callWS({ type: `priospotter/${type}`, list: this._d.list, ...(uid && { uid }), ...data }); }
    catch (err) { this._oops = this._t[err?.code] && err.code === "gone" ? this._t.gone : this._t.failed; }
    if (uid) this._busy.delete(uid);
    this._draw();
  }
}

if (!customElements.get("priospotter-card")) {
  customElements.define("priospotter-card", PrioSpotterCard);
  (window.customCards ||= []).push({ type: "priospotter-card", name: "PrioSpotter", description: "What matters right now, sorted by importance", preview: false });
}
