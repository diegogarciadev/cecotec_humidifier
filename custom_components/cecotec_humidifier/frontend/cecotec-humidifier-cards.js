/*
 * Cecotec Humidifier cards for Home Assistant
 * - cecotec-humidifier-card: mist, intensity, timer, continuous mode
 * - cecotec-light-card: light, brightness, RGB colour, effects
 * Entities are resolved from the selected device (no entity_id typing).
 */
const DOMAIN = "cecotec_humidifier";
const CARD_VERSION = "1.1.0";

const KEYS = {
  fan: "humidifier_fan",
  light: "humidifier_light",
  timer: "humidifier_timer",
  remaining: "humidifier_remaining_timer",
  continuous: "humidifier_continuousmode_switch",
  available: "humidifier_available_binary_sensor",
  connected: "humidifier_connected_binary_sensor",
};
const FALLBACK_DOMAIN = { fan: "fan", light: "light", timer: "select", remaining: "sensor", continuous: "switch" };

const PRESETS = [
  { mode: "low", icon: "mdi:fan-speed-1" },
  { mode: "medium", icon: "mdi:fan-speed-2" },
  { mode: "high", icon: "mdi:fan-speed-3" },
];

const EFFECT_SWATCH = {
  red: "rgb(255,0,0)", pink: "rgb(255,0,255)", blue: "rgb(0,0,255)", cyan: "rgb(0,255,255)",
  green: "rgb(0,255,0)", yellow: "rgb(255,255,0)", white: "rgb(255,255,255)",
  gray: "rgb(128,128,128)", orange: "rgb(255,140,0)",
  changing: "conic-gradient(red, yellow, lime, cyan, blue, magenta, red)",
  rhythm: "linear-gradient(90deg, #7b2ff7, #f107a3)",
};

const I18N = {
  es: {
    humidifier: "Humidificador", light: "Luz", on: "Encendido", off: "Apagado",
    light_on: "Encendida", light_off: "Apagada",
    low: "Baja", medium: "Media", high: "Alta", intensity: "Intensidad",
    timer: "Temporizador", timer_none: "Sin temporizador", remaining: "Restante",
    timer_hint: "Elegir «Sin temporizador» apaga el humidificador.",
    timer_needs_on: "Enciende el humidificador para programar el temporizador.",
    continuous: "Modo continuo", brightness: "Brillo", color: "Color", effects: "Efectos",
    bt_connected: "Conectado", bt_detected: "Detectado, sin conexión", bt_out: "Fuera de alcance",
    no_device: "Selecciona un humidificador en la configuración de la tarjeta.",
    not_found: "No se han encontrado entidades para este dispositivo.",
    device: "Dispositivo", name_override: "Nombre (opcional)",
    red: "Rojo", pink: "Rosa", blue: "Azul", cyan: "Cian", green: "Verde", yellow: "Amarillo",
    white: "Blanco", gray: "Gris", orange: "Naranja", changing: "Cambiante", rhythm: "Rítmico",
    card_h_name: "Cecotec Humidificador", card_h_desc: "Encendido, intensidad, temporizador y modo continuo.",
    card_l_name: "Cecotec Luz", card_l_desc: "Luz, brillo, color y efectos del humidificador.",
    quick_actions: "Acciones rápidas",
    gentle_mist: "Nebulización suave",
    max_mist: "Nebulización máxima",
    ambient_light: "Luz ambiente",
    turn_off_all: "Apagar todo",
    card_a_name: "Cecotec Acciones rápidas",
    card_a_desc: "Acciones predefinidas para el humidificador.",
  },
  en: {
    humidifier: "Humidifier", light: "Light", on: "On", off: "Off",
    light_on: "On", light_off: "Off",
    low: "Low", medium: "Medium", high: "High", intensity: "Intensity",
    timer: "Timer", timer_none: "No timer", remaining: "Remaining",
    timer_hint: "Selecting “No timer” turns the humidifier off.",
    timer_needs_on: "Turn the humidifier on to set the timer.",
    continuous: "Continuous mode", brightness: "Brightness", color: "Colour", effects: "Effects",
    bt_connected: "Connected", bt_detected: "Detected, not connected", bt_out: "Out of range",
    no_device: "Select a humidifier in the card configuration.",
    not_found: "No entities found for this device.",
    device: "Device", name_override: "Name (optional)",
    red: "Red", pink: "Pink", blue: "Blue", cyan: "Cyan", green: "Green", yellow: "Yellow",
    white: "White", gray: "Gray", orange: "Orange", changing: "Changing", rhythm: "Rhythm",
    card_h_name: "Cecotec Humidifier", card_h_desc: "Power, intensity, timer and continuous mode.",
    card_l_name: "Cecotec Light", card_l_desc: "Humidifier light, brightness, colour and effects.",
    quick_actions: "Quick actions",
    gentle_mist: "Gentle mist",
    max_mist: "Maximum mist",
    ambient_light: "Ambient light",
    turn_off_all: "Turn everything off",
    card_a_name: "Cecotec Quick Actions",
    card_a_desc: "Predefined humidifier actions.",
  },
};

function lang(hass) {
  const l = hass?.locale?.language || hass?.language || navigator.language || "en";
  return l.toLowerCase().startsWith("es") ? "es" : "en";
}
function t(hass, key) {
  return I18N[lang(hass)][key] ?? I18N.en[key] ?? key;
}
function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function deviceEntries(hass, deviceId) {
  return Object.values(hass?.entities || {}).filter((e) => e.device_id === deviceId && e.platform === DOMAIN);
}
function findEntities(hass, deviceId) {
  const out = {};
  if (!hass || !deviceId) return out;
  const entries = deviceEntries(hass, deviceId);
  for (const e of entries) {
    for (const [role, key] of Object.entries(KEYS)) if (e.translation_key === key) out[role] = e.entity_id;
  }
  for (const e of entries) {
    const d = e.entity_id.split(".")[0];
    for (const [role, dom] of Object.entries(FALLBACK_DOMAIN)) if (!out[role] && d === dom) out[role] = e.entity_id;
  }
  return out;
}
function firstDevice(hass) {
  const e = Object.values(hass?.entities || {}).find((x) => x.platform === DOMAIN && x.device_id);
  return e ? e.device_id : "";
}

const STYLE = `
  :host { display:block; }
  ha-card { padding:16px; display:flex; flex-direction:column; gap:14px; }
  .head { display:flex; align-items:center; gap:12px; }
  .badge { width:42px; height:42px; border-radius:50%; display:flex; align-items:center; justify-content:center;
           background:var(--secondary-background-color); color:var(--secondary-text-color); flex:none; }
  .badge.on { background:color-mix(in srgb, var(--cc-accent, var(--primary-color)) 22%, transparent); color:var(--cc-accent, var(--primary-color)); }
  .title { flex:1; min-width:0; }
  .name { font-weight:600; font-size:1.05rem; color:var(--primary-text-color); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .sub { font-size:.85rem; color:var(--secondary-text-color); }
  .power { width:44px; height:44px; border-radius:50%; border:none; cursor:pointer; flex:none;
           background:var(--secondary-background-color); color:var(--primary-text-color); }
  .power.on { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .power:focus-visible, button:focus-visible, select:focus-visible, input:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; }
  .label { font-size:.8rem; text-transform:uppercase; letter-spacing:.04em; color:var(--secondary-text-color); margin-bottom:6px; }
  .seg { display:grid; grid-template-columns:repeat(3,1fr); gap:6px; }
  .seg button { border:1px solid var(--divider-color); background:transparent; color:var(--primary-text-color);
                border-radius:12px; padding:10px 4px; cursor:pointer; display:flex; flex-direction:column; align-items:center; gap:4px; font:inherit; }
  .seg button.active { background:var(--cc-accent, var(--primary-color)); border-color:transparent; color:var(--text-primary-color, #fff); }
  button:disabled, select:disabled, input:disabled { opacity:.45; cursor:not-allowed; }
  .row { display:flex; align-items:center; gap:10px; }
  .row .grow { flex:1; }
  select { width:100%; padding:10px; border-radius:10px; border:1px solid var(--divider-color);
           background:var(--secondary-background-color); color:var(--primary-text-color); font:inherit; }
  .hint { font-size:.78rem; color:var(--secondary-text-color); margin-top:4px; }
  .remaining { font-variant-numeric:tabular-nums; color:var(--primary-text-color); white-space:nowrap; }
  .switch { position:relative; width:44px; height:24px; flex:none; }
  .switch:has(input:disabled) { opacity: 0.35; cursor: not-allowed; }
  .switch input { opacity:0; width:100%; height:100%; margin:0; cursor:pointer; position:absolute; z-index:1; }
  .switch span { position:absolute; inset:0; border-radius:12px; background:var(--disabled-color, #888); transition:.2s; }
  .switch span::after { content:""; position:absolute; top:3px; left:3px; width:18px; height:18px; border-radius:50%; background:#fff; transition:.2s; }
  .switch input:checked + span { background:var(--cc-accent, var(--primary-color)); }
  .switch input:checked + span::after { transform:translateX(20px); }
  input[type=range] { width:100%; accent-color:var(--cc-accent, var(--primary-color)); }
  input[type=color] { width:44px; height:32px; border:none; padding:0; background:none; cursor:pointer; }
  .chips { display:flex; flex-wrap:wrap; gap:8px; }
  .chip { display:flex; align-items:center; gap:6px; padding:6px 10px; border-radius:16px; cursor:pointer; font:inherit; font-size:.85rem;
          border:1px solid var(--divider-color); background:transparent; color:var(--primary-text-color); }
  .chip.active { border-color:var(--cc-accent, var(--primary-color)); box-shadow:0 0 0 1px var(--cc-accent, var(--primary-color)) inset; }
  .dot { width:14px; height:14px; border-radius:50%; border:1px solid var(--divider-color); flex:none; }
  .bt { display:flex; align-items:center; gap:6px; font-size:.82rem; color:var(--secondary-text-color); }
  .bt i { width:8px; height:8px; border-radius:50%; display:inline-block; }
  .msg { color:var(--secondary-text-color); padding:8px 0; }
  .quick-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .quick-button {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 8px;
    min-height: 92px;
    padding: 12px;
    border: 1px solid var(--divider-color);
    border-radius: 14px;
    background: var(--secondary-background-color);
    color: var(--primary-text-color);
    font: inherit;
    cursor: pointer;
    text-align: center;
  }

  .quick-button ha-icon {
    color: var(--primary-color);
  }

  .quick-button:disabled {
    opacity: 0.4;
    cursor: not-allowed;
  }

  .quick-button:not(:disabled):active {
    background: var(--primary-color);
    color: var(--text-primary-color, #fff);
  }
`;

class CecotecBaseCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }
  static getConfigElement() {
    return document.createElement("cecotec-card-editor");
  }
  static getStubConfig(hass) {
    return { device: firstDevice(hass) };
  }
  setConfig(config) {
    if (!config) throw new Error("Invalid configuration");
    this._config = { ...config };
    this._sig = null;
    if (this._hass) this._update(true);
  }
  set hass(hass) {
    this._hass = hass;
    this._update(false);
  }
  getCardSize() {
    return 4;
  }
  _update(force) {
    const ents = findEntities(this._hass, this._config?.device);
    const sig = JSON.stringify([lang(this._hass), this._config, Object.entries(ents).map(([r, id]) => {
      const s = this._hass?.states[id];
      return [r, s?.state, s?.attributes];
    })]);
    if (!force && sig === this._sig) return;
    const timerSelect = this.shadowRoot.querySelector("#timer");
    if (
      !force &&
      timerSelect &&
      this.shadowRoot.activeElement === timerSelect
    ) {
      return;
    }
    this._sig = sig;
    this._ents = ents;
    this._render();
  }
  _state(role) {
    const id = this._ents?.[role];
    return id ? this._hass.states[id] : undefined;
  }
  _deviceName() {
    if (this._config?.name) return this._config.name;
    const d = this._hass?.devices?.[this._config?.device];
    return d ? d.name_by_user || d.name : "Cecotec";
  }
  _call(domain, service, data) {
    return this._hass.callService(domain, service, data).catch((err) => {
      this.dispatchEvent(new CustomEvent("hass-notification", {
        detail: { message: err?.message || String(err) }, bubbles: true, composed: true,
      }));
    });
  }
  _btHtml() {
    const c = this._state("connected")?.state === "on";
    const a = this._state("available")?.state === "on";
    const [color, key] = c ? ["var(--success-color, #43a047)", "bt_connected"]
      : a ? ["var(--warning-color, #ffa600)", "bt_detected"]
      : ["var(--error-color, #db4437)", "bt_out"];
    return `<div class="bt" role="status"><i style="background:${color}"></i><ha-icon icon="mdi:bluetooth" style="--mdc-icon-size:16px"></ha-icon>${esc(t(this._hass, key))}</div>`;
  }
  _shell(body) {
    const oldSelect = this.shadowRoot.querySelector("#timer");
    const newContent = document.createElement("div");

    newContent.innerHTML = `<style>${STYLE}</style><ha-card>${body}</ha-card>`;

    const newSelect = newContent.querySelector("#timer");

    if (oldSelect && newSelect) {
      const selectedValue = newSelect.value;

      newSelect.replaceWith(oldSelect);

      oldSelect.disabled = newSelect.disabled;

      // Sincronizar con Home Assistant cuando no se está editando
      if (this.shadowRoot.activeElement !== oldSelect) {
        oldSelect.value = selectedValue;
      }
    }

    this.shadowRoot.replaceChildren(...newContent.childNodes);
  }
  _guard(requiredRole) {
    if (!this._hass) return false;
    if (!this._config?.device) { this._shell(`<div class="msg">${esc(t(this._hass, "no_device"))}</div>`); return false; }
    if (!this._ents?.[requiredRole]) { this._shell(`<div class="msg">${esc(t(this._hass, "not_found"))}</div>`); return false; }
    return true;
  }
}

class CecotecHumidifierCard extends CecotecBaseCard {
  _render() {
    if (!this._guard("fan")) return;
    const h = this._hass;
    const fan = this._state("fan");
    const timer = this._state("timer");
    const remaining = this._state("remaining");
    const cont = this._state("continuous");
    const unavailable = !fan || fan.state === "unavailable";
    const on = fan?.state === "on";
    const preset = fan?.attributes?.preset_mode;
    const sub = on ? `${t(h, "on")}${preset ? " · " + t(h, preset) : ""}` : t(h, "off");

    const seg = PRESETS.map((p) => `
      <button type="button" data-preset="${p.mode}" class="${on && preset === p.mode ? "active" : ""}"
        ${!on || unavailable ? "disabled" : ""} aria-pressed="${on && preset === p.mode}">
        <ha-icon icon="${p.icon}"></ha-icon><span>${esc(t(h, p.mode))}</span>
      </button>`).join("");

    let timerHtml = "";
    if (timer) {
      const opts = timer.attributes?.options || [];
      const tDisabled = !on || timer.state === "unavailable";
      const options = opts.map((o) => `<option value="${esc(o)}" ${o === timer.state ? "selected" : ""}>${esc(o === "off" ? t(h, "timer_none") : o)}</option>`).join("");
      const mins = Number(remaining?.state);
      const rem = remaining && mins > 0 ? `<span class="remaining" title="${esc(t(h, "remaining"))}"><ha-icon icon="mdi:timer-sand" style="--mdc-icon-size:18px"></ha-icon> ${esc(remaining.attributes?.formatted || mins + " min")}</span>` : "";
      timerHtml = `<div>
        <div class="label">${esc(t(h, "timer"))}</div>
        <div class="row"><div class="grow"><select id="timer" aria-label="${esc(t(h, "timer"))}" ${tDisabled ? "disabled" : ""}>${options}</select></div>${rem}</div>
        <div class="hint">${esc(t(h, on ? "timer_hint" : "timer_needs_on"))}</div>
      </div>`;
    }

    const contHtml = cont ? `<div class="row">
        <ha-icon icon="mdi:sync"></ha-icon><span class="grow">${esc(t(h, "continuous"))}</span>
        <label class="switch"><input id="cont" type="checkbox" role="switch" aria-label="${esc(t(h, "continuous"))}"
          ${cont.state === "on" ? "checked" : ""} ${!on || cont.state === "unavailable" ? "disabled" : ""}><span></span></label>
      </div>` : "";

    this._shell(`
      <div class="head">
        <div class="badge ${on ? "on" : ""}"><ha-icon icon="mdi:air-humidifier"></ha-icon></div>
        <div class="title"><div class="name">${esc(this._deviceName())}</div><div class="sub">${esc(sub)}</div></div>
        <button type="button" class="power ${on ? "on" : ""}" id="power" aria-label="${esc(t(h, "humidifier"))}" aria-pressed="${on}" ${unavailable ? "disabled" : ""}>
          <ha-icon icon="mdi:power"></ha-icon></button>
      </div>
      <div><div class="label">${esc(t(h, "intensity"))}</div><div class="seg">${seg}</div></div>
      ${timerHtml}
      ${contHtml}
      ${this._btHtml()}`);

    const root = this.shadowRoot;
    root.getElementById("power")?.addEventListener("click", () =>
      this._call("fan", on ? "turn_off" : "turn_on", { entity_id: this._ents.fan }));
    root.querySelectorAll("[data-preset]").forEach((b) => b.addEventListener("click", () =>
      this._call("fan", "set_preset_mode", { entity_id: this._ents.fan, preset_mode: b.dataset.preset })));
    const timerSelect = root.getElementById("timer");
    if (timerSelect && !timerSelect._cecotecListenerAdded) {
      timerSelect._cecotecListenerAdded = true;

      timerSelect.addEventListener("change", async (ev) => {
        const selectedOption = ev.target.value;

        ev.target.blur();

        await this._call("select", "select_option", {
          entity_id: this._ents.timer,
          option: selectedOption
        });

        this._update(true);
      });
    }
    root.getElementById("cont")?.addEventListener("change", (ev) =>
      this._call("switch", ev.target.checked ? "turn_on" : "turn_off", { entity_id: this._ents.continuous }));
  }
}

class CecotecLightCard extends CecotecBaseCard {
  _render() {
    if (!this._guard("light")) return;
    const h = this._hass;
    const light = this._state("light");
    const unavailable = !light || light.state === "unavailable";
    const on = light?.state === "on";
    const a = light?.attributes || {};
    const rgb = Array.isArray(a.rgb_color) ? a.rgb_color : [255, 255, 255];
    const hex = "#" + rgb.map((v) => Math.max(0, Math.min(255, Number(v) || 0)).toString(16).padStart(2, "0")).join("");
    const bri = Math.max(1, Math.min(255, Number(a.brightness) || 255));
    const pct = Math.round((bri / 255) * 100);
    const sub = on ? `${t(h, "light_on")} · ${pct}%${a.effect ? " · " + t(h, a.effect) : ""}` : t(h, "light_off");
    this.style.setProperty("--cc-accent", on ? `rgb(${rgb.join(",")})` : "");

    const chips = (a.effect_list || []).map((e) => `
      <button type="button" class="chip ${on && a.effect === e ? "active" : ""}" data-effect="${esc(e)}"
        ${unavailable ? "disabled" : ""} aria-pressed="${on && a.effect === e}">
        <span class="dot" style="background:${EFFECT_SWATCH[e] || "var(--secondary-text-color)"}"></span>${esc(t(h, e))}
      </button>`).join("");

    this._shell(`
      <div class="head">
        <div class="badge ${on ? "on" : ""}"><ha-icon icon="${on ? "mdi:lightbulb" : "mdi:lightbulb-off"}"></ha-icon></div>
        <div class="title"><div class="name">${esc(this._deviceName())}</div><div class="sub">${esc(sub)}</div></div>
        <button type="button" class="power ${on ? "on" : ""}" id="power" aria-label="${esc(t(h, "light"))}" aria-pressed="${on}" ${unavailable ? "disabled" : ""}>
          <ha-icon icon="mdi:power"></ha-icon></button>
      </div>
      <div>
        <div class="label">${esc(t(h, "brightness"))} · <span id="pct">${pct}%</span></div>
        <input id="bri" type="range" min="1" max="255" value="${bri}" aria-label="${esc(t(h, "brightness"))}" ${!on || unavailable ? "disabled" : ""}>
      </div>
      <div class="row">
        <span class="grow label" style="margin:0">${esc(t(h, "color"))}</span>
        <input id="color" type="color" value="${hex}" aria-label="${esc(t(h, "color"))}" ${unavailable ? "disabled" : ""}>
      </div>
      ${chips ? `<div><div class="label">${esc(t(h, "effects"))}</div><div class="chips">${chips}</div></div>` : ""}
      ${this._btHtml()}`);

    const root = this.shadowRoot;
    const id = this._ents.light;
    root.getElementById("power")?.addEventListener("click", () =>
      this._call("light", on ? "turn_off" : "turn_on", { entity_id: id }));
    const briEl = root.getElementById("bri");
    briEl?.addEventListener("input", (ev) => {
      root.getElementById("pct").textContent = Math.round((ev.target.value / 255) * 100) + "%";
    });
    briEl?.addEventListener("change", (ev) =>
      this._call("light", "turn_on", { entity_id: id, brightness: Number(ev.target.value) }));
    root.getElementById("color")?.addEventListener("change", (ev) => {
      const v = ev.target.value;
      const c = [1, 3, 5].map((i) => parseInt(v.slice(i, i + 2), 16));
      if (c.every((n) => Number.isFinite(n))) this._call("light", "turn_on", { entity_id: id, rgb_color: c });
    });
    root.querySelectorAll("[data-effect]").forEach((b) => b.addEventListener("click", () =>
      this._call("light", "turn_on", { entity_id: id, effect: b.dataset.effect })));
  }
}

class CecotecQuickActionsCard extends CecotecBaseCard {
  _render() {
    if (!this._guard("fan")) return;

    const h = this._hass;

    const actions = [
      {
        id: "gentle_mist",
        icon: "mdi:weather-fog"
      },
      {
        id: "max_mist",
        icon: "mdi:weather-windy"
      },
      {
        id: "ambient_light",
        icon: "mdi:lightbulb-on"
      },
      {
        id: "turn_off_all",
        icon: "mdi:power-off"
      }
    ];

    const connected =
      this._state("connected")?.state === "on";

    const buttons = actions.map((action) => `
      <button
        type="button"
        class="quick-button"
        data-action="${action.id}"
        ${!connected ? "disabled" : ""}
      >
        <ha-icon icon="${action.icon}"></ha-icon>
        <span>${esc(t(h, action.id))}</span>
      </button>
    `).join("");

    this._shell(`
      <div class="head">
        <div class="badge">
          <ha-icon icon="mdi:lightning-bolt"></ha-icon>
        </div>

        <div class="title">
          <div class="name">
            ${esc(t(h, "quick_actions"))}
          </div>
          <div class="sub">
            ${esc(this._deviceName())}
          </div>
        </div>
      </div>

      <div class="quick-grid">
        ${buttons}
      </div>

      ${this._btHtml()}
    `);

    this.shadowRoot
      .querySelectorAll("[data-action]")
      .forEach((button) => {
        button.addEventListener("click", async () => {
          if (button.disabled) return;

          button.disabled = true;

          try {
            await this._call(
              DOMAIN,
              button.dataset.action,
              {
                device_id: this._config.device
              }
            );
          } finally {
            button.disabled = false;
          }
        });
      });
  }
}

class CecotecCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    this._render();
  }
  set hass(hass) {
    this._hass = hass;
    this._render();
  }
  _render() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => t(this._hass, s.name === "device" ? "device" : "name_override");
      this._form.addEventListener("value-changed", (ev) => {
        this._config = { ...this._config, ...ev.detail.value };
        if (!this._config.name) delete this._config.name;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this._config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = this._config;
    this._form.schema = [
      { name: "device", required: true, selector: { device: { filter: { integration: DOMAIN } } } },
      { name: "name", selector: { text: {} } },
    ];
  }
}

const define = (tag, cls) => { if (!customElements.get(tag)) customElements.define(tag, cls); };
define("cecotec-humidifier-card", CecotecHumidifierCard);
define("cecotec-light-card", CecotecLightCard);
define("cecotec-card-editor", CecotecCardEditor);
define("cecotec-quick-actions-card", CecotecQuickActionsCard);

window.customCards = window.customCards || [];
const uiLang = (navigator.language || "en").toLowerCase().startsWith("es") ? "es" : "en";
for (const [type, n, d] of [
  ["cecotec-humidifier-card", "card_h_name", "card_h_desc"],
  ["cecotec-light-card", "card_l_name", "card_l_desc"],
  ["cecotec-quick-actions-card", "card_a_name", "card_a_desc"]
]) {
  if (!window.customCards.some((c) => c.type === type)) {
    window.customCards.push({
      type,
      name: I18N[uiLang][n],
      description: I18N[uiLang][d],
      preview: true,
      documentationURL:
        "https://github.com/diegogarciadev/cecotec_humidifier"
    });
  }
}
console.info(`%c CECOTEC-CARDS %c ${CARD_VERSION} `, "background:#03a9f4;color:#fff", "background:#444;color:#fff");
