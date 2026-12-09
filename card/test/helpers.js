export const CARD_PATH = "../../custom_components/ovenbird/frontend/ovenbird-card.js";

export const NOW = new Date("2026-12-09T12:00:00Z");

const ENTITY_DOMAINS = {
  connectivity: "binary_sensor",
  health_problem: "binary_sensor",
  alarm: "binary_sensor",
  publishing: "binary_sensor",
  away: "binary_sensor",
  control_mode: "sensor",
  water_setpoint: "sensor",
  pump_water_target: "sensor",
  room_temperature: "sensor",
  room_target: "sensor",
  outside_temperature: "sensor",
  decision_reason: "sensor",
  active_alarms: "sensor",
  boost_end: "sensor",
  away_end: "sensor",
  boost: "switch",
  wood_stove: "switch",
  pause: "button",
};

const CALM_STATES = {
  connectivity: ["on", {}],
  health_problem: ["off", {}],
  alarm: ["off", { codes: [], messages: [], alarms: [], critical: false }],
  publishing: ["on", { refusals: [] }],
  away: ["off", {}],
  control_mode: ["auto", {}],
  water_setpoint: ["38.4", { unit_of_measurement: "°C" }],
  pump_water_target: ["38", { unit_of_measurement: "°C" }],
  room_temperature: ["20.8", { unit_of_measurement: "°C" }],
  room_target: ["21", { unit_of_measurement: "°C" }],
  outside_temperature: ["4.5", { unit_of_measurement: "°C" }],
  decision_reason: ["curve", { note: "", code: "curve" }],
  active_alarms: ["0", { alarms: [] }],
  boost_end: ["unknown", {}],
  away_end: ["unknown", {}],
  boost: ["off", {}],
  wood_stove: ["off", {}],
  pause: ["unknown", {}],
};

/**
 * Build a fake Home Assistant object with the entities of one ovenbird.
 *
 * @param {object} [options] Scenario options.
 * @param {Record<string, [string, object]>} [options.states] State overrides by translation key.
 * @param {string[]} [options.omit] Translation keys without an entity.
 * @param {string} [options.device] Device id of the entities.
 * @param {object} [options.hass] Extra fields for the hass object.
 * @returns {object} The hass object.
 */
export function makeHass({ states = {}, omit = [], device = "dev1", hass = {} } = {}) {
  const entities = {};
  const stateMap = {};
  const merged = { ...CALM_STATES, ...states };
  for (const [key, domain] of Object.entries(ENTITY_DOMAINS)) {
    if (omit.includes(key)) continue;
    const id = `${domain}.${device}_${key}`;
    entities[id] = {
      entity_id: id,
      device_id: device,
      platform: "ovenbird",
      translation_key: key,
      display_precision:
        key.endsWith("temperature") || key.endsWith("target") || key.endsWith("setpoint")
          ? 1
          : undefined,
    };
    const [state, attributes] = merged[key];
    stateMap[id] = { entity_id: id, state, attributes };
  }
  return {
    entities,
    states: stateMap,
    language: "en",
    locale: { language: "en", number_format: "language", time_format: "24", time_zone: "local" },
    config: { time_zone: "UTC" },
    callService: async () => {},
    ...hass,
  };
}

/**
 * Entity id of a translation key in a hass object.
 *
 * @param {object} hass Fake hass.
 * @param {string} key Translation key.
 * @returns {string} Entity id.
 */
export function idOf(hass, key) {
  return Object.values(hass.entities).find((entry) => entry.translation_key === key)?.entity_id;
}

/**
 * Change a state in a fake hass object, as a new hass with new state objects.
 *
 * @param {object} hass Fake hass.
 * @param {string} key Translation key.
 * @param {string} state New state.
 * @param {object} [attributes] New attributes, the old ones when omitted.
 * @returns {object} New hass object.
 */
export function withState(hass, key, state, attributes) {
  const id = idOf(hass, key);
  const old = hass.states[id];
  return {
    ...hass,
    states: { ...hass.states, [id]: { ...old, state, attributes: attributes ?? old.attributes } },
  };
}

/**
 * Create a mounted card.
 *
 * @param {object} config Card config.
 * @param {object} hass Fake hass.
 * @returns {HTMLElement} The card in the document.
 */
export function mount(config, hass) {
  const card = document.createElement("ovenbird-card");
  card.setConfig(config);
  card.hass = hass;
  document.body.append(card);
  return card;
}

export const q = (card, selector) => card.shadowRoot.querySelector(selector);
export const qa = (card, selector) => [...card.shadowRoot.querySelectorAll(selector)];
export const visible = (node) => Boolean(node) && !node.hidden;
export const textOf = (node) => node.textContent.replace(/[ \t\r\n]+/g, " ").trim();
