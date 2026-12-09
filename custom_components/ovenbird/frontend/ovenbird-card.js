/**
 * Dashboard card of the ovenbird integration.
 *
 * One plain ES module without dependencies. Entities are found through the
 * entity registry (`platform` and `translation_key`), never by entity id.
 * Tests, lint and the visual harness live in the `card` folder of the repository.
 */

const CARD_TYPE = "ovenbird-card";
const PLATFORM = "ovenbird";
const DOCUMENTATION_URL = "https://github.com/dennisbakhuis/ovenbird-ha-integration";
const TICK_MS = 30000;
const NBSP = " ";
const MAX_ALARMS = 5;

const BOOLEAN_OPTIONS = [
  "show_controls",
  "show_link",
  "show_boost",
  "show_wood_stove",
  "show_pause",
  "show_alarms",
  "compact",
];

const STRINGS = {
  en: {
    statusOk: "All fine",
    statusAttention: "Attention",
    statusUnreachable: "Unreachable",
    statusNoData: "No data",
    unreachableTitle: "ovenbird cannot be reached",
    unreachableSince: "No contact since {time} ({ago}).",
    unreachableUnknown: "Home Assistant cannot reach ovenbird.",
    noDataTitle: "No data from ovenbird",
    noDataText:
      "The ovenbird integration does not provide data right now. Check Settings, then Devices and services.",
    healthTitle: "ovenbird is not ready",
    healthText: "ovenbird answers but says that it is not ready.",
    moreProblems: "{count} more",
    since: "Since {time}",
    emptyTitle: "No ovenbird found",
    emptyText: "Set up the ovenbird integration first, then this card shows your heating.",
    chooseTitle: "More than one ovenbird found",
    chooseText: "Pick the one to show in the card options.",
    missingTitle: "This ovenbird was not found",
    missingText:
      "The device in the card options does not exist or has no entities. Pick another one.",
    room: "Room",
    target: "Target {value}",
    waterSetpoint: "Water setpoint",
    pumpReports: "Pump reports {value}",
    outside: "Outside",
    why: "Why this setpoint",
    mode: "Mode",
    sending: "ovenbird sends its values to the heat pump.",
    notSendingShort: "Not sending",
    modes: {
      auto: "Automatic",
      shadow: "Shadow",
      paused: "Paused",
      manual: "Manual",
      off: "Off",
    },
    modeNotes: {
      auto: "",
      shadow: "ovenbird watches and decides, but the heat pump keeps its own settings.",
      paused: "ovenbird keeps deciding but sends nothing.",
      manual: "Only the values you set yourself are sent.",
      off: "ovenbird does not decide or send anything.",
    },
    autoNotSending: "ovenbird decides, but is not sending to the heat pump right now.",
    openOvenbird: "Open ovenbird",
    resumeHint: "Resuming is done in ovenbird itself.",
    boost: "Boost",
    boostUntil: "Boost until {time}",
    boostRunning: "Boost is running",
    left: "{time} left",
    away: "Away",
    awayUntil: "Away until {time}",
    awayReturning: "Warming up for your return",
    stove: "Wood stove mode",
    stoveControl: "Wood stove",
    stoveOn: "Wood stove mode is on",
    stoveOnHint: "ovenbird heats less with the heat pump.",
    on: "On",
    off: "Off",
    controls: "Controls",
    pause: "Pause",
    pauseAsk: "Pause ovenbird?",
    pauseExplain:
      "ovenbird keeps deciding but sends nothing to the heat pump. You can only resume in ovenbird itself, not here.",
    pauseConfirm: "Pause now",
    cancel: "Cancel",
    paused: "Paused",
    actionFailed: "That did not work: {message}",
    alarms: "Also active",
    alarmSince: "since {time}",
    moreAlarms: "and {count} more",
    severity: { critical: "Critical", warning: "Warning", info: "Info" },
    unknown: "Unknown",
    now: "now",
    dayAt: "{day} at {time}",
    loading: "Loading",
    reasons: {
      curve: "Following the outside temperature",
      room_feedback: "Adjusting to the room temperature",
      start_ramp: "Starting slowly",
      cycling_protect: "Keeping the pump running for a minimum time",
      defrost_freeze: "Holding steady while the pump defrosts",
      dhw_freeze: "Holding steady while the pump makes hot water",
      room_stale: "The room value is too old",
      room_implausible: "The room value does not look right",
      heishamon_dead: "HeishaMon does not respond",
      mode_mismatch: "The pump mode does not match",
      mode_unknown: "The pump mode is unknown",
      mode_off: "The pump is off",
      inputs_missing: "Some values are missing",
      safety_clamp: "Held at a safety limit",
      deadband_hold: "The change was too small to send",
      dwell_hold: "Waiting before the next change",
      override: "Set by hand",
      override_missing: "The value set by hand is missing",
      plan_preheat: "Warming up ahead of the plan",
      plan_setback: "Lowering ahead of the plan",
      pump_duty_heat: "Pump speed for heating",
      pump_duty_idle: "Pump speed at rest",
      quiet_schedule: "Quiet hours are active",
      quiet_start: "Quiet after a start",
      stove: "The wood stove burns, so the heat pump heats less",
      room_target: "A temporary room temperature applies",
      away: "You are away",
      summer: "Summer stop",
    },
    alarmTitles: {
      mode_mismatch: "Pump mode does not match",
      verification_failed: "Command not confirmed",
      write_budget: "Write budget almost used",
      foreign_writer: "Someone else changed the pump",
      hold_latched: "ovenbird waits for a release",
      heishamon_restarted: "HeishaMon restarted",
      correction_failed: "Safety correction failed",
      setpoint_above_max: "Setpoint above the maximum",
      outlet_overshoot: "Water leaving the pump is too hot",
      low_flow: "Low water flow",
      low_flow_defrost: "No water flow during defrost",
      pump_error: "Pump error",
      backup_heater: "Backup heater is on",
      backup_heater_allowed: "Backup heater is allowed",
      heating_off_outdoor: "Above the heating off temperature",
      defrost_stuck: "Defrost takes too long",
      room_below_floor: "The room is too cold",
      room_sensor_silent: "Room sensor is silent",
      room_sensor_quiet: "Room sensor gives no sign of life",
      room_report_overdue: "Room report is late",
      room_implausible: "The room value does not look right",
      ha_link_down: "Link with Home Assistant is down",
      command_hold: "Commands are on hold",
      config_reset: "Configuration was reset",
      pump_setting_changed: "A pump setting changed",
      stove_mode: "Wood stove mode",
      envelope_mismatch: "Value outside the safety rule",
      envelope_correction: "Corrected by the safety rule",
      notify_failing: "Notifications do not arrive",
      release_interrupted: "Handing back control was interrupted",
      stove_reference_missing: "Reference room has no reading",
      archive_failing: "Yearly archive fails",
      archive_rebuilt: "Archive month rebuilt",
      room_unit_refused: "Room value has no unit",
      outside_sensor_stale: "Outside sensor is not fresh",
      outside_sensor_implausible: "Outside sensor does not look right",
      mqtt_connection_reverted: "Broker change was reverted",
      mqtt_revert_failed: "Broker change is stuck",
    },
    editor: {
      device_id: "ovenbird device",
      device_id_helper: "Only needed when you have more than one ovenbird.",
      url: "Address of the ovenbird app",
      url_helper:
        "Only needed when the address Home Assistant uses is not the one your browser can reach.",
      show_link: "Show the link to ovenbird",
      name: "Name",
      compact: "Compact",
      show_alarms: "Show alarms",
      show_controls: "Show controls (off by default)",
      show_boost: "Boost control",
      show_wood_stove: "Wood stove control",
      show_pause: "Pause control",
    },
    description: "Heating status and the everyday controls of your ovenbird heat pump controller.",
  },
  nl: {
    statusOk: "Alles in orde",
    statusAttention: "Aandacht",
    statusUnreachable: "Niet bereikbaar",
    statusNoData: "Geen gegevens",
    unreachableTitle: "ovenbird is niet bereikbaar",
    unreachableSince: "Geen contact sinds {time} ({ago}).",
    unreachableUnknown: "Home Assistant kan ovenbird niet bereiken.",
    noDataTitle: "Geen gegevens van ovenbird",
    noDataText:
      "De ovenbird integratie levert nu geen gegevens. Kijk bij Instellingen, Apparaten en diensten.",
    healthTitle: "ovenbird is niet gereed",
    healthText: "ovenbird antwoordt, maar meldt dat het niet gereed is.",
    moreProblems: "nog {count}",
    since: "Sinds {time}",
    emptyTitle: "Geen ovenbird gevonden",
    emptyText: "Stel eerst de ovenbird integratie in. Daarna toont deze kaart je verwarming.",
    chooseTitle: "Meer dan één ovenbird gevonden",
    chooseText: "Kies bij de kaartopties welke je wilt tonen.",
    missingTitle: "Deze ovenbird is niet gevonden",
    missingText:
      "Het apparaat in de kaartopties bestaat niet of heeft geen entiteiten. Kies een ander apparaat.",
    room: "Kamer",
    target: "Streef {value}",
    waterSetpoint: "Watertemperatuur",
    pumpReports: "Pomp meldt {value}",
    outside: "Buiten",
    why: "Waarom deze watertemperatuur",
    mode: "Modus",
    sending: "ovenbird stuurt zijn waarden naar de warmtepomp.",
    notSendingShort: "Stuurt niet door",
    modes: {
      auto: "Automatisch",
      shadow: "Meekijken",
      paused: "Gepauzeerd",
      manual: "Handmatig",
      off: "Uit",
    },
    modeNotes: {
      auto: "",
      shadow: "ovenbird kijkt mee en beslist, maar de warmtepomp houdt zijn eigen instellingen.",
      paused: "ovenbird blijft beslissen, maar stuurt niets door.",
      manual: "Alleen de waarden die je zelf instelt worden doorgestuurd.",
      off: "ovenbird beslist niets en stuurt niets door.",
    },
    autoNotSending: "ovenbird beslist, maar stuurt nu niets naar de warmtepomp.",
    openOvenbird: "Open ovenbird",
    resumeHint: "Hervatten doe je in ovenbird zelf.",
    boost: "Boost",
    boostUntil: "Boost tot {time}",
    boostRunning: "Boost loopt",
    left: "nog {time}",
    away: "Afwezig",
    awayUntil: "Afwezig tot {time}",
    awayReturning: "Warmt op voor je terugkomst",
    stove: "Houtkachelmodus",
    stoveControl: "Houtkachel",
    stoveOn: "Houtkachelmodus staat aan",
    stoveOnHint: "ovenbird verwarmt minder met de warmtepomp.",
    on: "Aan",
    off: "Uit",
    controls: "Bediening",
    pause: "Pauzeren",
    pauseAsk: "ovenbird pauzeren?",
    pauseExplain:
      "ovenbird blijft beslissen, maar stuurt niets naar de warmtepomp. Hervatten kan alleen in ovenbird zelf, niet hier.",
    pauseConfirm: "Nu pauzeren",
    cancel: "Annuleren",
    paused: "Gepauzeerd",
    actionFailed: "Dat is niet gelukt: {message}",
    alarms: "Ook actief",
    alarmSince: "sinds {time}",
    moreAlarms: "en nog {count}",
    severity: { critical: "Kritiek", warning: "Waarschuwing", info: "Info" },
    unknown: "Onbekend",
    now: "nu",
    dayAt: "{day} om {time}",
    loading: "Laden",
    reasons: {
      curve: "Volgt de buitentemperatuur",
      room_feedback: "Stuurt bij op de kamertemperatuur",
      start_ramp: "Rustige start",
      cycling_protect: "Houdt de pomp een minimale tijd aan",
      defrost_freeze: "Houdt vast tijdens het ontdooien",
      dhw_freeze: "Houdt vast tijdens het maken van warm water",
      room_stale: "De kamerwaarde is te oud",
      room_implausible: "De kamerwaarde lijkt niet te kloppen",
      heishamon_dead: "HeishaMon reageert niet",
      mode_mismatch: "De modus van de pomp klopt niet",
      mode_unknown: "De modus van de pomp is onbekend",
      mode_off: "De pomp staat uit",
      inputs_missing: "Er ontbreken gegevens",
      safety_clamp: "Vastgehouden op een veiligheidsgrens",
      deadband_hold: "De wijziging was te klein om te sturen",
      dwell_hold: "Wacht met de volgende wijziging",
      override: "Handmatig ingesteld",
      override_missing: "De handmatige waarde ontbreekt",
      plan_preheat: "Warmt op volgens het plan",
      plan_setback: "Gaat omlaag volgens het plan",
      pump_duty_heat: "Pompsnelheid bij verwarmen",
      pump_duty_idle: "Pompsnelheid in rust",
      quiet_schedule: "De stille uren zijn actief",
      quiet_start: "Rustig na een start",
      stove: "De houtkachel brandt, dus de warmtepomp verwarmt minder",
      room_target: "Een tijdelijke kamertemperatuur geldt",
      away: "Je bent afwezig",
      summer: "Zomerstop",
    },
    alarmTitles: {
      mode_mismatch: "Pompmodus klopt niet",
      verification_failed: "Opdracht niet bevestigd",
      write_budget: "Schrijfbudget bijna op",
      foreign_writer: "Iemand anders wijzigde de pomp",
      hold_latched: "ovenbird wacht op vrijgave",
      heishamon_restarted: "HeishaMon is herstart",
      correction_failed: "Veiligheidscorrectie mislukt",
      setpoint_above_max: "Watertemperatuur boven het maximum",
      outlet_overshoot: "Aanvoerwater is te heet",
      low_flow: "Laag debiet",
      low_flow_defrost: "Geen doorstroming tijdens ontdooien",
      pump_error: "Pompfout",
      backup_heater: "Bijverwarming staat aan",
      backup_heater_allowed: "Bijverwarming is toegestaan",
      heating_off_outdoor: "Boven de uitschakeltemperatuur van de verwarming",
      defrost_stuck: "Ontdooien duurt te lang",
      room_below_floor: "De kamer is te koud",
      room_sensor_silent: "Kamersensor is stil",
      room_sensor_quiet: "Kamersensor laat niets horen",
      room_report_overdue: "Kamermelding is te laat",
      room_implausible: "De kamerwaarde lijkt niet te kloppen",
      ha_link_down: "Verbinding met Home Assistant is verbroken",
      command_hold: "Opdrachten zijn geblokkeerd",
      config_reset: "Configuratie is teruggezet",
      pump_setting_changed: "Een pompinstelling is gewijzigd",
      stove_mode: "Houtkachelmodus",
      envelope_mismatch: "Waarde buiten de veiligheidsregel",
      envelope_correction: "Gecorrigeerd door de veiligheidsregel",
      notify_failing: "Meldingen komen niet aan",
      release_interrupted: "Teruggeven van de regeling is onderbroken",
      stove_reference_missing: "Referentieruimte zonder meting",
      archive_failing: "Jaararchief faalt",
      archive_rebuilt: "Archiefmaand opnieuw opgebouwd",
      room_unit_refused: "Kamerwaarde zonder eenheid",
      outside_sensor_stale: "Buitensensor is niet vers",
      outside_sensor_implausible: "Buitensensor lijkt niet te kloppen",
      mqtt_connection_reverted: "Wijziging van de broker teruggedraaid",
      mqtt_revert_failed: "Wijziging van de broker vastgelopen",
    },
    editor: {
      device_id: "ovenbird apparaat",
      device_id_helper: "Alleen nodig als je meer dan één ovenbird hebt.",
      url: "Adres van de ovenbird app",
      url_helper:
        "Alleen nodig als het adres dat Home Assistant gebruikt niet het adres is waarmee jouw browser ovenbird bereikt.",
      show_link: "Link naar ovenbird tonen",
      name: "Naam",
      compact: "Compact",
      show_alarms: "Alarmen tonen",
      show_controls: "Bediening tonen (standaard uit)",
      show_boost: "Boost bediening",
      show_wood_stove: "Houtkachel bediening",
      show_pause: "Pauze bediening",
    },
    description:
      "Status van de verwarming en de dagelijkse bediening van je ovenbird warmtepompregelaar.",
  },
};

let lastLanguage = "en";

/**
 * Pick the card language from the Home Assistant settings.
 *
 * @param {object | undefined} hass Home Assistant object.
 * @returns {"en" | "nl"} Language code with a fallback to English.
 */
export function pickLanguage(hass) {
  const raw = hass?.locale?.language || hass?.language || "";
  const base = String(raw).toLowerCase().split(/[-_]/)[0];
  return base in STRINGS ? base : "en";
}

/**
 * Fill the placeholders of a text.
 *
 * @param {string} template Text with `{name}` placeholders.
 * @param {Record<string, string | number>} values Replacement values.
 * @returns {string} The finished text.
 */
function fill(template, values) {
  return template.replace(/\{(\w+)\}/g, (_, key) => String(values[key] ?? ""));
}

const NUMBER_LOCALES = {
  comma_decimal: "en-US",
  decimal_comma: "de-DE",
  space_comma: "ru-RU",
};

const formatterCache = new Map();

/**
 * Return a cached Intl formatter.
 *
 * @param {string} kind Formatter class name on `Intl`.
 * @param {string | undefined} tag Locale tag.
 * @param {object} options Formatter options.
 * @returns {object} The formatter.
 */
function formatter(kind, tag, options) {
  const key = `${kind}|${tag}|${JSON.stringify(options)}`;
  let found = formatterCache.get(key);
  if (!found) {
    try {
      found = new Intl[kind](tag, options);
    } catch {
      const fallback = { ...options };
      delete fallback.timeZone;
      found = new Intl[kind](tag, fallback);
    }
    formatterCache.set(key, found);
  }
  return found;
}

/**
 * Collect the locale settings the card honours.
 *
 * @param {object} hass Home Assistant object.
 * @returns {object} Language, locale tags, clock and time zone.
 */
function localeOf(hass) {
  const language = pickLanguage(hass);
  const raw = hass?.locale?.language || hass?.language || language;
  const numberFormat = hass?.locale?.number_format;
  const timeFormat = hass?.locale?.time_format;
  const zone = hass?.locale?.time_zone === "server" ? hass?.config?.time_zone : undefined;
  let numberTag = raw;
  if (numberFormat in NUMBER_LOCALES) numberTag = NUMBER_LOCALES[numberFormat];
  else if (numberFormat === "system") numberTag = undefined;
  return {
    language,
    tag: raw,
    numberTag,
    noGrouping: numberFormat === "none",
    hour12: timeFormat === "12" ? true : timeFormat === "24" ? false : undefined,
    timeZone: zone,
  };
}

/**
 * Format a number with the user's number format.
 *
 * @param {object} locale Locale settings from {@link localeOf}.
 * @param {number} value The number.
 * @param {number | undefined} precision Fixed decimals, or up to one decimal.
 * @returns {string} The formatted number.
 */
function formatNumber(locale, value, precision) {
  const options =
    precision === undefined
      ? { maximumFractionDigits: 1 }
      : { minimumFractionDigits: precision, maximumFractionDigits: precision };
  if (locale.noGrouping) options.useGrouping = false;
  return formatter("NumberFormat", locale.numberTag, options).format(value);
}

/**
 * Format the time of day.
 *
 * @param {object} locale Locale settings.
 * @param {Date} date The moment.
 * @returns {string} For example `18:30`.
 */
function formatClock(locale, date) {
  return formatter("DateTimeFormat", locale.tag, {
    hour: "numeric",
    minute: "2-digit",
    hour12: locale.hour12,
    timeZone: locale.timeZone,
  }).format(date);
}

/**
 * Count the calendar day of a moment in the user's time zone.
 *
 * @param {object} locale Locale settings.
 * @param {Date} date The moment.
 * @returns {number} Days since the epoch of the calendar date.
 */
function dayNumber(locale, date) {
  const parts = formatter("DateTimeFormat", "en-US", {
    year: "numeric",
    month: "numeric",
    day: "numeric",
    timeZone: locale.timeZone,
  }).formatToParts(date);
  const pick = (type) => Number(parts.find((part) => part.type === type).value);
  return Math.round(Date.UTC(pick("year"), pick("month") - 1, pick("day")) / 86400000);
}

/**
 * Format a moment as a short absolute text such as `18:30` or `Sat 27 Dec at 18:00`.
 *
 * @param {object} locale Locale settings.
 * @param {object} text Strings of the language.
 * @param {Date} date The moment.
 * @param {Date} now The current time.
 * @returns {string} The text.
 */
export function formatMoment(locale, text, date, now) {
  const clock = formatClock(locale, date);
  const diff = dayNumber(locale, date) - dayNumber(locale, now);
  if (diff === 0) return clock;
  let day;
  if (diff === 1 || diff === -1) {
    const word = formatter("RelativeTimeFormat", locale.tag, { numeric: "auto" }).format(
      diff,
      "day",
    );
    day = word.charAt(0).toLocaleUpperCase(locale.tag) + word.slice(1);
  } else {
    day = formatter("DateTimeFormat", locale.tag, {
      weekday: "short",
      day: "numeric",
      month: "short",
      timeZone: locale.timeZone,
    }).format(date);
  }
  return fill(text.dayAt, { day, time: clock });
}

/**
 * Format how long ago a moment was.
 *
 * @param {object} locale Locale settings.
 * @param {Date} date The moment.
 * @param {Date} now The current time.
 * @returns {string} For example `5 minutes ago`.
 */
function formatAgo(locale, date, now) {
  const seconds = Math.max(0, Math.round((now - date) / 1000));
  const rtf = formatter("RelativeTimeFormat", locale.tag, { numeric: "auto" });
  if (seconds < 60) return rtf.format(0, "second");
  if (seconds < 3600) return rtf.format(-Math.floor(seconds / 60), "minute");
  if (seconds < 172800) return rtf.format(-Math.floor(seconds / 3600), "hour");
  return rtf.format(-Math.floor(seconds / 86400), "day");
}

/**
 * Format a remaining duration with hours and minutes.
 *
 * @param {object} locale Locale settings.
 * @param {number} milliseconds Time left.
 * @returns {string} For example `1 hr 20 min`.
 */
function formatDuration(locale, milliseconds) {
  const minutes = Math.max(1, Math.ceil(milliseconds / 60000));
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  const unit = (value, name) =>
    formatter("NumberFormat", locale.numberTag, {
      style: "unit",
      unit: name,
      unitDisplay: "short",
    }).format(value);
  const parts = [];
  if (hours > 0) parts.push(unit(hours, "hour"));
  if (rest > 0 || hours === 0) parts.push(unit(rest, "minute"));
  return parts.join(" ");
}

/**
 * Parse a timestamp state or attribute.
 *
 * @param {unknown} value ISO 8601 text.
 * @returns {Date | null} The moment, or `null`.
 */
function parseTime(value) {
  if (typeof value !== "string" || !value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

/**
 * Tell whether a value is an http or https address.
 *
 * @param {unknown} value Candidate address.
 * @returns {boolean} True for a valid http(s) URL.
 */
function isHttpUrl(value) {
  if (typeof value !== "string") return false;
  try {
    const url = new URL(value.trim());
    return url.protocol === "http:" || url.protocol === "https:";
  } catch {
    return false;
  }
}

/**
 * Check the card configuration and throw a clear error when it is wrong.
 *
 * @param {unknown} config The configuration from the dashboard.
 * @returns {object} A copy of the configuration with defaults left out.
 */
export function validateConfig(config) {
  if (!config || typeof config !== "object" || Array.isArray(config)) {
    throw new Error("ovenbird card: the configuration must be an object.");
  }
  for (const option of BOOLEAN_OPTIONS) {
    if (config[option] !== undefined && typeof config[option] !== "boolean") {
      throw new Error(`ovenbird card: "${option}" must be true or false.`);
    }
  }
  if (
    config.device_id !== undefined &&
    (typeof config.device_id !== "string" || !config.device_id.trim())
  ) {
    throw new Error('ovenbird card: "device_id" must be the id of an ovenbird device.');
  }
  if (config.url !== undefined && config.url !== "" && !isHttpUrl(config.url)) {
    throw new Error('ovenbird card: "url" must be an http or https address.');
  }
  if (config.name !== undefined && typeof config.name !== "string") {
    throw new Error('ovenbird card: "name" must be text.');
  }
  return { ...config };
}

/**
 * Find the ovenbird entities in the entity registry, grouped by device.
 *
 * @param {object} hass Home Assistant object.
 * @param {string | undefined} deviceId Device chosen in the card options.
 * @returns {{kind: string, deviceId?: string, ids?: Record<string, string>}} The outcome.
 */
export function discover(hass, deviceId) {
  const devices = new Map();
  for (const entry of Object.values(hass?.entities ?? {})) {
    if (entry.platform !== PLATFORM || !entry.translation_key || entry.disabled_by) continue;
    const key = entry.device_id || "";
    if (!devices.has(key)) devices.set(key, {});
    devices.get(key)[entry.translation_key] = entry.entity_id;
  }
  if (deviceId) {
    const ids = devices.get(deviceId);
    return ids ? { kind: "ok", deviceId, ids } : { kind: devices.size ? "missing" : "none" };
  }
  if (devices.size === 0) return { kind: "none" };
  if (devices.size > 1) return { kind: "many" };
  const [[onlyDevice, ids]] = devices;
  return { kind: "ok", deviceId: onlyDevice, ids };
}

/**
 * Build everything the card shows from the Home Assistant state.
 *
 * Pure function: no DOM, no side effects.
 *
 * @param {object} hass Home Assistant object.
 * @param {object} config Validated card configuration.
 * @param {{kind: string, ids?: Record<string, string>}} found Result of {@link discover}.
 * @param {Date} now The current time.
 * @returns {object} The view model.
 */
export function buildModel(hass, config, found, now) {
  const locale = localeOf(hass);
  const text = STRINGS[locale.language];
  const model = {
    locale,
    text,
    name: config.name || "ovenbird",
    compact: config.compact === true,
    notice: null,
    url: null,
    hint: "",
    status: {
      kind: "ok",
      severity: "ok",
      label: text.statusOk,
      icon: "mdi:check-circle-outline",
      entity: "",
    },
    banner: null,
    unreachable: false,
  };
  const device = found.deviceId ? hass.devices?.[found.deviceId] : undefined;
  const candidate = config.url ? config.url : device?.configuration_url;
  if (config.show_link !== false && isHttpUrl(candidate)) model.url = candidate.trim();
  if (found.kind !== "ok") {
    const keys = { none: "empty", many: "choose", missing: "missing" };
    const key = keys[found.kind];
    model.notice = { title: text[`${key}Title`], text: text[`${key}Text`] };
    model.status = null;
    return model;
  }

  const ids = found.ids;
  const get = (key) => {
    const id = ids[key];
    const state = id ? hass.states?.[id] : undefined;
    if (!state) return null;
    const ok = state.state !== "unavailable" && state.state !== "unknown";
    return { id, state: state.state, attrs: state.attributes || {}, ok };
  };
  const registry = (key) => (ids[key] ? hass.entities?.[ids[key]] : undefined);

  const temperature = (key) => {
    const entity = get(key);
    if (!entity) return null;
    const number = entity.ok ? Number(entity.state) : Number.NaN;
    const precision = registry(key)?.display_precision;
    const unit = entity.attrs.unit_of_measurement;
    const shown = Number.isFinite(number)
      ? formatNumber(locale, number, Number.isInteger(precision) ? precision : undefined) +
        (unit ? NBSP + unit : "")
      : "";
    return { id: entity.id, value: Number.isFinite(number) ? number : null, text: shown || "–" };
  };

  const connectivity = get("connectivity");
  const health = get("health_problem");
  const alarm = get("alarm");
  const alarmCount = get("active_alarms");
  const problems = alarmList(alarm?.attrs.alarms);
  const everything = alarmList(alarmCount?.attrs.alarms);
  const alarms = (everything.length ? everything : problems).sort((a, b) => b.rank - a.rank);

  const alarmTitle = (item) => {
    const known = text.alarmTitles[item.code];
    return known || item.message || item.code || text.severity[item.severity] || text.unknown;
  };

  let bannerItem = null;
  let moreText;
  let healthLeft = false;
  let healthReason = "";
  if (connectivity && connectivity.state === "off") {
    const since = parseTime(connectivity.attrs.unreachable_since);
    const problem =
      typeof connectivity.attrs.problem === "string" ? connectivity.attrs.problem : "";
    model.unreachable = true;
    model.status = {
      kind: "unreachable",
      severity: "error",
      label: text.statusUnreachable,
      icon: "mdi:lan-disconnect",
      entity: connectivity.id,
    };
    model.banner = {
      severity: "error",
      solid: true,
      icon: "mdi:lan-disconnect",
      title: text.unreachableTitle,
      message: since
        ? fill(text.unreachableSince, {
            time: formatMoment(locale, text, since, now),
            ago: formatAgo(locale, since, now),
          })
        : text.unreachableUnknown,
      detail: "",
      extra: usefulProblem(problem),
      entity: connectivity.id,
    };
  } else if (connectivity && !connectivity.ok) {
    model.unreachable = true;
    model.status = {
      kind: "nodata",
      severity: "error",
      label: text.statusNoData,
      icon: "mdi:cloud-off-outline",
      entity: connectivity.id,
    };
    model.banner = {
      severity: "error",
      solid: true,
      icon: "mdi:cloud-off-outline",
      title: text.noDataTitle,
      message: text.noDataText,
      detail: "",
      extra: "",
      entity: connectivity.id,
    };
  } else {
    const healthBad = health?.state === "on";
    const alarmBad = alarm?.state === "on" || (!alarm && alarms.some((item) => item.rank >= 2));
    if (healthBad || alarmBad) {
      const critical =
        alarm?.attrs.critical === true || alarms.some((item) => item.severity === "critical");
      const first = alarms.find((item) => item.rank >= 2) || alarms[0];
      const useAlarm = alarmBad && (critical || !healthBad) && first;
      const reason =
        typeof health?.attrs.reason === "string" && health.attrs.reason
          ? health.attrs.reason
          : text.healthText;
      const problemCount = alarms.filter((item) => item.rank >= 2).length + (healthBad ? 1 : 0);
      const severity = healthBad || critical ? "error" : "warning";
      let title = text.healthTitle;
      let message = reason;
      let detail = "";
      let entity = health?.id || "";
      if (useAlarm) {
        bannerItem = first;
        title = alarmTitle(first);
        message =
          locale.language === "en" || !text.alarmTitles[first.code]
            ? first.message && first.message !== title
              ? first.message
              : ""
            : "";
        const since = parseTime(first.since);
        detail = since ? fill(text.since, { time: formatMoment(locale, text, since, now) }) : "";
        entity = alarm?.id || alarmCount?.id || "";
      }
      moreText = problemCount > 1 ? fill(text.moreProblems, { count: problemCount - 1 }) : "";
      model.status = {
        kind: "attention",
        severity,
        label: text.statusAttention,
        icon: severity === "error" ? "mdi:alert-circle-outline" : "mdi:alert-outline",
        entity,
      };
      model.banner = {
        severity,
        solid: severity === "error",
        icon: model.status.icon,
        title,
        message,
        detail,
        more: moreText,
        extra: "",
        entity,
      };
      healthLeft = healthBad && Boolean(bannerItem);
      healthReason = reason;
    } else if (connectivity) {
      model.status.entity = connectivity.id;
    } else {
      model.status.entity = alarm?.id || health?.id || "";
    }
  }

  const room = temperature("room_temperature");
  const target = temperature("room_target");
  model.room = room;
  model.target =
    target && target.value !== null
      ? { id: target.id, text: fill(text.target, { value: target.text }) }
      : target
        ? { id: target.id, text: fill(text.target, { value: "–" }) }
        : null;
  const setpoint = temperature("water_setpoint");
  const pump = temperature("pump_water_target");
  model.setpoint = setpoint;
  model.pump = pump ? { id: pump.id, text: fill(text.pumpReports, { value: pump.text }) } : null;
  model.outside = temperature("outside_temperature");

  const reason = get("decision_reason");
  if (reason?.ok) {
    const known = text.reasons[reason.state];
    const note = typeof reason.attrs.note === "string" ? reason.attrs.note : "";
    model.reason = {
      id: reason.id,
      text: known || reason.state,
      note: locale.language === "en" || !known ? note : "",
    };
  } else {
    model.reason = null;
  }

  const mode = get("control_mode");
  const publishing = get("publishing");
  const modeCode = mode?.ok ? mode.state : "";
  if (mode && modeCode && !model.unreachable) {
    const sending = publishing?.ok ? publishing.state === "on" : null;
    const label = text.modes[modeCode] || modeCode;
    const quiet = modeCode === "auto" && sending === false;
    let tip = text.modeNotes[modeCode] || "";
    if (quiet) tip = text.autoNotSending;
    else if (modeCode === "auto" && sending) tip = text.sending;
    model.mode = {
      id: mode.id,
      code: modeCode,
      label: quiet ? text.notSendingShort : label,
      tip,
    };
  } else {
    model.mode = null;
  }

  const boost = get("boost");
  const boostEnd = get("boost_end");
  if (boost?.state === "on") {
    const end = boostEnd?.ok ? parseTime(boostEnd.state) : null;
    const remainingSeconds = Number(boostEnd?.attrs.remaining_s);
    let remaining = null;
    if (end) remaining = Math.max(0, end - now);
    else if (Number.isFinite(remainingSeconds)) remaining = remainingSeconds * 1000;
    model.boost = {
      id: boostEnd?.id || boost.id,
      title: end
        ? fill(text.boostUntil, { time: formatMoment(locale, text, end, now) })
        : text.boostRunning,
      sub: remaining !== null ? fill(text.left, { time: formatDuration(locale, remaining) }) : "",
    };
  } else {
    model.boost = null;
  }

  const away = get("away");
  const awayEnd = get("away_end");
  if (away?.state === "on") {
    const end = awayEnd?.ok ? parseTime(awayEnd.state) : parseTime(away.attrs.until);
    model.away = {
      id: awayEnd?.id || away.id,
      title: end ? fill(text.awayUntil, { time: formatMoment(locale, text, end, now) }) : text.away,
      sub: away.attrs.phase === "returning" ? text.awayReturning : "",
    };
  } else {
    model.away = null;
  }

  const stove = get("wood_stove");
  model.stove =
    stove?.state === "on" ? { id: stove.id, title: text.stoveOn, sub: text.stoveOnHint } : null;

  const pause = get("pause");
  const isPaused = mode?.state === "paused";
  model.controls = {
    boost: boost
      ? { id: boost.id, on: boost.state === "on", disabled: !boost.ok || model.unreachable }
      : null,
    stove: stove
      ? { id: stove.id, on: stove.state === "on", disabled: !stove.ok || model.unreachable }
      : null,
    pause:
      pause && !isPaused
        ? { id: pause.id, disabled: pause.state === "unavailable" || model.unreachable }
        : null,
  };

  model.hint = mode?.state === "paused" ? text.resumeHint : "";
  model.alarms = alarms
    .filter((item) => item !== bannerItem)
    .map((item) => {
      const since = parseTime(item.since);
      return {
        severity: item.severity,
        title: alarmTitle(item),
        severityLabel: text.severity[item.severity] || text.severity.info,
        sub: since ? fill(text.alarmSince, { time: formatAgo(locale, since, now) }) : "",
        entity: alarmCount?.id || alarm?.id || "",
      };
    });
  if (healthLeft) {
    model.alarms.unshift({
      severity: "critical",
      title: text.healthTitle,
      severityLabel: text.severity.critical,
      sub: healthReason,
      entity: health.id,
    });
  }
  return model;
}

/**
 * Keep a technical problem text only when it says more than "cannot connect".
 *
 * @param {string} problem Text from the connection sensor.
 * @returns {string} The text, or an empty string.
 */
function usefulProblem(problem) {
  const plain = problem
    .toLowerCase()
    .replace(/[^a-z ]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  const bland = [
    "",
    "cannot connect",
    "can t connect",
    "connection failed",
    "connection error",
    "unreachable",
  ];
  return bland.includes(plain) ? "" : problem;
}

/**
 * Normalise the alarm list attribute of an ovenbird entity.
 *
 * @param {unknown} value The `alarms` attribute.
 * @returns {Array<{code: string, severity: string, message: string, since: string, rank: number}>} Alarms.
 */
function alarmList(value) {
  if (!Array.isArray(value)) return [];
  const ranks = { critical: 3, warning: 2, info: 1 };
  return value
    .filter((item) => item && typeof item === "object")
    .map((item) => {
      const severity = item.severity in ranks ? item.severity : "info";
      return {
        code: typeof item.code === "string" ? item.code : "",
        severity,
        message: typeof item.message === "string" ? item.message : "",
        since: item.since,
        rank: ranks[severity],
      };
    });
}

const STYLE = `
:host { display: block; container-type: inline-size; }
* { box-sizing: border-box; }
ha-card { display: block; }
button { font: inherit; color: inherit; background: none; border: 0; margin: 0; padding: 0; text-align: inherit; cursor: pointer; }
button:disabled, button[aria-disabled="true"] { cursor: default; }
button:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; border-radius: 8px; }
[hidden] { display: none !important; }
.card { --accent: var(--success-color, #43a047); padding: 16px; display: flex; flex-direction: column; gap: 14px; color: var(--primary-text-color); line-height: 1.35; }
.card[data-severity="warning"] { --accent: var(--warning-color, #ffa600); }
.card[data-severity="error"] { --accent: var(--error-color, #db4437); }
.head { display: flex; align-items: center; gap: 8px; min-height: 32px; }
.logo { --ovenbird-ink: var(--primary-text-color); display: inline-flex; flex: none; }
.logo svg { width: 32px; height: 32px; display: block; }
.name { margin: 0; flex: 0 1 auto; min-width: 0; min-width: 0; font-size: 1.1rem; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pill { flex: none; display: inline-flex; align-items: center; gap: 6px; max-width: 100%; padding: 4px 12px 4px 8px; border-radius: 999px; font-size: 0.85rem; font-weight: 500; background: color-mix(in srgb, var(--accent) 18%, transparent); color: var(--primary-text-color); }
.pill ha-icon { --mdc-icon-size: 18px; color: var(--accent); flex: none; }
.pill span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.banner { display: flex; gap: 12px; padding: 12px 14px; border-radius: 12px; border-left: 4px solid var(--accent); background: color-mix(in srgb, var(--accent) 14%, transparent); }
.banner[data-solid] { background: var(--accent); border-left-color: transparent; color: var(--text-primary-color, #fff); }
.banner > ha-icon { --mdc-icon-size: 24px; flex: none; margin-top: 1px; color: var(--accent); }
.banner[data-solid] > ha-icon { color: inherit; }
.banner-text { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 2px; }
.banner-title { font-weight: 600; overflow-wrap: anywhere; }
.banner-message, .banner-detail, .banner-extra { font-size: 0.9rem; overflow-wrap: anywhere; }
.banner-detail { opacity: 0.85; }
.banner-extra { opacity: 0.85; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.notice { padding: 8px 0 4px; display: flex; flex-direction: column; gap: 4px; }
.notice-title { font-weight: 600; }
.notice-text { color: var(--secondary-text-color); font-size: 0.9rem; }
.body { display: flex; flex-direction: column; gap: 14px; }
.now { display: grid; gap: 12px; grid-template-columns: minmax(0, 1fr); }
.hero { display: flex; flex-direction: column; gap: 2px; padding: 0; min-width: 0; }
.hero-label { font-size: 0.85rem; color: var(--secondary-text-color); }
.hero-value { font-size: 2.75rem; line-height: 1.05; font-weight: 400; letter-spacing: -0.01em; font-variant-numeric: tabular-nums; min-height: 1.05em; white-space: nowrap; }
.hero-target { font-size: 0.95rem; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; min-height: 1.35em; }
.facts { display: flex; flex-direction: column; min-width: 0; }
.row { display: grid; grid-template-columns: 1fr auto; align-items: center; column-gap: 12px; width: 100%; padding: 8px 0; border-top: 1px solid var(--divider-color); min-width: 0; }
.row:first-child { border-top: 0; padding-top: 0; }
.row:last-child { padding-bottom: 0; }
.row-label { display: flex; flex-direction: column; min-width: 0; }
.row-title { color: var(--secondary-text-color); font-size: 0.9rem; }
.row-sub { color: var(--secondary-text-color); font-size: 0.8rem; font-variant-numeric: tabular-nums; }
.row-value { font-size: 1.1rem; font-weight: 500; font-variant-numeric: tabular-nums; text-align: right; white-space: nowrap; }
.active { display: flex; flex-direction: column; gap: 8px; }
.tag { display: grid; grid-template-columns: auto 1fr; column-gap: 12px; align-items: center; width: 100%; padding: 8px 12px; border-radius: 12px; background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
.tag ha-icon { --mdc-icon-size: 22px; color: var(--primary-color); grid-row: span 2; }
.tag-title { font-weight: 500; overflow-wrap: anywhere; }
.tag-sub { font-size: 0.85rem; color: var(--secondary-text-color); grid-column: 2; }
.tag-sub:empty { display: none; }
.tag:has(.tag-sub:empty) ha-icon { grid-row: auto; }
.controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; }
.ctl { display: flex; align-items: center; gap: 10px; min-height: 48px; padding: 8px 12px; border-radius: 12px; border: 1px solid var(--divider-color); min-width: 0; }
.ctl ha-icon { --mdc-icon-size: 22px; color: var(--secondary-text-color); flex: none; }
.ctl-text { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.ctl-label { font-weight: 500; overflow-wrap: anywhere; }
.ctl-state { font-size: 0.8rem; color: var(--secondary-text-color); }
button.ctl[data-action="pause"] .ctl-label { flex: 1; min-width: 0; }
.ctl[aria-checked="true"] { background: color-mix(in srgb, var(--primary-color) 16%, transparent); border-color: var(--primary-color); }
.ctl[aria-checked="true"] ha-icon { color: var(--primary-color); }
.ctl:disabled, .ctl[aria-disabled="true"] { opacity: 0.5; }
.ctl[aria-busy="true"] { opacity: 0.7; }
.confirm { display: flex; flex-direction: column; gap: 8px; padding: 12px 14px; border-radius: 12px; border: 1px solid var(--warning-color, #ffa600); background: color-mix(in srgb, var(--warning-color, #ffa600) 12%, transparent); }
.confirm-title { font-weight: 600; }
.confirm-text { font-size: 0.9rem; }
.confirm-actions { display: flex; flex-wrap: wrap; gap: 8px; }
.btn { padding: 8px 16px; min-height: 40px; border-radius: 999px; font-weight: 500; border: 1px solid var(--divider-color); }
.btn[data-primary] { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
.error { margin: 0; padding: 8px 12px; border-radius: 12px; font-size: 0.9rem; background: color-mix(in srgb, var(--error-color, #db4437) 14%, transparent); }
.alarms { display: flex; flex-direction: column; }
.alarms-title { font-size: 0.8rem; color: var(--secondary-text-color); padding-bottom: 4px; }
.alarm:last-child { padding-bottom: 0; }
.alarm { display: grid; grid-template-columns: auto 1fr; column-gap: 10px; align-items: start; width: 100%; padding: 6px 0; border-top: 1px solid var(--divider-color); }
.alarm ha-icon { --mdc-icon-size: 20px; margin-top: 1px; }
.alarm[data-severity="critical"] ha-icon { color: var(--error-color, #db4437); }
.alarm[data-severity="warning"] ha-icon { color: var(--warning-color, #ffa600); }
.alarm[data-severity="info"] ha-icon { color: var(--info-color, var(--primary-color)); }
.alarm-title { font-weight: 500; overflow-wrap: anywhere; }
.alarm-sub { font-size: 0.8rem; color: var(--secondary-text-color); grid-column: 2; }
.alarm-more { font-size: 0.85rem; color: var(--secondary-text-color); padding-top: 4px; }
.link { flex: none; display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 50%; color: var(--secondary-text-color); text-decoration: none; }
.link:hover { color: var(--primary-text-color); background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); }
.link:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
.link ha-icon { --mdc-icon-size: 18px; }
.titles { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; gap: 0; }
.title-line { display: flex; align-items: center; gap: 4px; min-width: 0; }
.subtitle { display: block; max-width: 100%; font-size: 0.8rem; line-height: 1.3; color: var(--secondary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.subtitle span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tipwrap { position: relative; display: block; max-width: 100%; min-width: 0; }


.row-line { position: relative; display: flex; align-items: center; gap: 2px; }
.info { flex: none; display: inline-flex; align-items: center; justify-content: center; width: 32px; height: 32px; margin: -7px -4px -7px -6px; border-radius: 50%; color: var(--secondary-text-color); }
.info ha-icon { --mdc-icon-size: 16px; }
.info:hover { color: var(--primary-text-color); }
.tip { display: none; position: absolute; z-index: 2; top: calc(100% + 4px); right: 0; width: max-content; max-width: min(240px, 70cqw); padding: 8px 10px; border-radius: 8px; font-size: 0.85rem; font-weight: 400; line-height: 1.35; text-align: left; white-space: normal; background: var(--primary-text-color); color: var(--card-background-color); box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25); pointer-events: none; }
.row-line .tip, .titles .tip { right: auto; left: 0; }
.tipwrap:not([data-tip]) .tip { display: none !important; }
.tipwrap:hover .tip, .tipwrap:focus-within .tip, .row-line:hover .info + .tip, .row-line:focus-within .info + .tip { display: block; }
.card[data-compact] { padding: 12px; gap: 10px; }
.card[data-compact] .body { gap: 8px; }
.card[data-compact] .hero-value { font-size: 2rem; }
.card[data-compact] .row-sub { display: none; }
.card[data-compact] .ctl { min-height: 40px; padding: 6px 10px; }
.card[data-compact] .ctl-state { display: none; }
.card[data-compact] .row { padding: 4px 0; }
.card[data-compact] .row:first-child { padding-top: 0; }
.card[data-compact] .row:last-child { padding-bottom: 0; }
@container (max-width: 439px) {
  .card:not([data-compact]) .controls { grid-template-columns: 1fr; }
  .card:not([data-compact]) .ctl-text { flex-direction: row; align-items: center; justify-content: space-between; gap: 8px; }
}
@container (min-width: 440px) {
  .now { grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); align-items: start; column-gap: 24px; }
  .hero-value { font-size: 3.25rem; }
  .card[data-compact] .hero-value { font-size: 2.25rem; }
}
@media (prefers-reduced-motion: no-preference) {
  .ctl, .pill, .banner, .tag, .reason, .btn { transition: background-color 0.2s, border-color 0.2s, opacity 0.2s; }
}
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
}
`;

/** The ovenbird mark; its dark parts follow the text colour of the theme. */
const MARK =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><path d="M4 56 H60" stroke="#3F73AA" stroke-width="4" stroke-linecap="round"/><path d="M10 56 C10 39 19.5 29 33 29 C46.5 29 56 39 56 56 Z" fill="#8F3F1C"/><path d="M8 54 C8 37 17.5 27 31 27 C44.5 27 54 37 54 54 Z" fill="#C9652E"/><path d="M13 44 C14.5 36.5 20.5 31.5 27 30.3" fill="none" stroke="#E7A274" stroke-width="2" stroke-linecap="round"/><path d="M24 54 V47.5 A7 7 0 0 1 38 47.5 V54 Z" fill="var(--ovenbird-ink)"/><path d="M31 53.6 C27.6 53.6 27.6 49.2 31 45.6 C34.4 49.2 34.4 53.6 31 53.6 Z" fill="#F0842F"/><g fill="var(--ovenbird-ink)"><path d="M28.8 20.6 L21.6 26.6 L24.8 27 L28 23.8 Z"/><ellipse cx="30.8" cy="17.6" rx="4.2" ry="6.4" transform="rotate(28 30.8 17.6)"/><circle cx="34.6" cy="10" r="3"/><path d="M37.1 9.1 Q40.2 9.6 42.6 11.4 L37.3 11.1 Z"/></g><g stroke="var(--ovenbird-ink)" stroke-width="1.3" stroke-linecap="round"><path d="M29.6 23 L29.2 27.2"/><path d="M31.8 22.6 L32.5 27.2"/></g><circle cx="35.3" cy="9.4" r="0.8" fill="var(--card-background-color, #fff)"/></svg>';

/**
 * Create an element with a class and attributes.
 *
 * @param {string} tag Tag name.
 * @param {string} [className] Class names.
 * @param {Record<string, string>} [attributes] Attributes to set.
 * @returns {HTMLElement} The element.
 */
function create(tag, className, attributes) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  for (const [name, value] of Object.entries(attributes || {})) node.setAttribute(name, value);
  return node;
}

/**
 * Set the text of a node when it changed.
 *
 * @param {Node} node The node.
 * @param {string} value The text.
 */
function setText(node, value) {
  if (node.textContent !== value) node.textContent = value;
}

/**
 * Set an attribute only when it changed, and remove it for `null`.
 *
 * @param {Element} node The element.
 * @param {string} name Attribute name.
 * @param {string | null} value Attribute value.
 */
function setAttr(node, name, value) {
  if (value === null) {
    if (node.hasAttribute(name)) node.removeAttribute(name);
  } else if (node.getAttribute(name) !== value) {
    node.setAttribute(name, value);
  }
}

/**
 * Show or hide an element.
 *
 * @param {HTMLElement} node The element.
 * @param {boolean} visible Whether it is shown.
 */
function show(node, visible) {
  if (node.hidden === visible) node.hidden = !visible;
}

/**
 * Point a button at an entity for the more-info dialog.
 *
 * @param {HTMLElement} node The button.
 * @param {string | undefined} entityId Entity to open, empty for none.
 * @param {string} label Accessible name.
 */
function link(node, entityId, label) {
  setAttr(node, "data-entity", entityId || null);
  setAttr(node, "aria-label", label);
  node.disabled = !entityId;
}

/** The ovenbird dashboard card. */
class OvenbirdCard extends HTMLElement {
  constructor() {
    super();
    this._config = null;
    this._hass = null;
    this._found = null;
    this._lastEntities = undefined;
    this._lastStates = [];
    this._lastLocale = undefined;
    this._lastLanguage = undefined;
    this._configVersion = 0;
    this._renderedVersion = -1;
    this._timer = null;
    this._confirming = false;
    this._busy = new Set();
    this._error = "";
    this._model = null;
    this._build();
  }

  /**
   * Apply the dashboard configuration.
   *
   * @param {object} config Card configuration.
   */
  setConfig(config) {
    this._config = validateConfig(config);
    this._found = null;
    this._configVersion += 1;
    if (this._hass) this._render();
  }

  /**
   * Receive Home Assistant. Renders only when something relevant changed.
   *
   * @param {object} hass Home Assistant object.
   */
  set hass(hass) {
    this._hass = hass;
    lastLanguage = pickLanguage(hass);
    if (!this._config) return;
    if (this._changed(hass)) this._render();
  }

  get hass() {
    return this._hass;
  }

  connectedCallback() {
    this._timer = setInterval(() => {
      if (this._hass && this._config && this._needsTick()) this._render();
    }, TICK_MS);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._timer = null;
  }

  /**
   * Estimate the height in units of 50 pixels for the masonry view.
   *
   * @returns {number} The card size.
   */
  getCardSize() {
    const model = this._model;
    if (!model || model.notice) return 3;
    let size = model.compact ? 3 : 4;
    if (model.banner) size += 1;
    size += [model.boost, model.away, model.stove].filter(Boolean).length;
    if (this._showAnyControl()) size += 1;
    if (model.hint) size += 1;
    if (this._config?.show_alarms !== false) size += Math.min(model.alarms.length, MAX_ALARMS);
    return size;
  }

  /**
   * Default size in the sections view.
   *
   * @returns {object} Grid options.
   */
  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: this._config?.compact ? 4 : 6 };
  }

  /**
   * Starting configuration for the card picker. One ovenbird needs no options.
   *
   * @returns {object} The configuration.
   */
  static getStubConfig() {
    return {};
  }

  /**
   * Describe the visual editor as a form.
   *
   * @returns {object} Schema, labels and validation for the form.
   */
  static getConfigForm() {
    const labels = () => STRINGS[lastLanguage].editor;
    return {
      schema: [
        { name: "device_id", selector: { device: { integration: PLATFORM } } },
        { name: "name", selector: { text: {} } },
        { name: "url", selector: { text: { type: "url" } } },
        {
          type: "grid",
          name: "",
          schema: [
            { name: "compact", selector: { boolean: {} } },
            { name: "show_alarms", selector: { boolean: {} } },
            { name: "show_link", selector: { boolean: {} } },
            { name: "show_controls", selector: { boolean: {} } },
            { name: "show_boost", selector: { boolean: {} } },
            { name: "show_wood_stove", selector: { boolean: {} } },
            { name: "show_pause", selector: { boolean: {} } },
          ],
        },
      ],
      computeLabel: (schema) => labels()[schema.name] || schema.name,
      computeHelper: (schema) => labels()[`${schema.name}_helper`] || "",
      assertConfig: (config) => {
        validateConfig(config);
      },
    };
  }

  _showAnyControl() {
    const config = this._config || {};
    if (config.show_controls !== true) return false;
    const controls = this._model?.controls;
    if (!controls) return false;
    return (
      (controls.boost && config.show_boost !== false) ||
      (controls.stove && config.show_wood_stove !== false) ||
      (controls.pause && config.show_pause !== false)
    );
  }

  _needsTick() {
    const model = this._model;
    return Boolean(
      model &&
      (model.boost || model.away || model.unreachable || model.banner || model.alarms?.length),
    );
  }

  _changed(hass) {
    if (this._renderedVersion !== this._configVersion) return true;
    if (hass.entities !== this._lastEntities) return true;
    if (hass.locale !== this._lastLocale || hass.language !== this._lastLanguage) return true;
    const ids = this._usedIds();
    if (ids.length !== this._lastStates.length) return true;
    return ids.some((id, index) => hass.states?.[id] !== this._lastStates[index]);
  }

  _usedIds() {
    return this._found?.ids ? Object.values(this._found.ids) : [];
  }

  _render() {
    const hass = this._hass;
    if (!hass || !this._config) return;
    if (!this._found || hass.entities !== this._lastEntities) {
      this._found = discover(hass, this._config.device_id);
    }
    this._lastEntities = hass.entities;
    this._lastLocale = hass.locale;
    this._lastLanguage = hass.language;
    this._lastStates = this._usedIds().map((id) => hass.states?.[id]);
    this._renderedVersion = this._configVersion;
    this._model = buildModel(hass, this._config, this._found, new Date());
    this._patch(this._model);
  }

  _build() {
    const root = this.attachShadow({ mode: "open" });
    const style = create("style");
    style.textContent = STYLE;
    const refs = (this._ui = {});

    refs.card = create("div", "card");
    refs.haCard = create("ha-card");
    refs.haCard.append(refs.card);

    refs.head = create("div", "head");
    refs.logo = create("span", "logo");
    refs.logo.innerHTML = MARK;
    refs.name = create("h2", "name");
    refs.link = create("a", "link", { target: "_blank", rel: "noopener noreferrer" });
    refs.link.append(create("ha-icon", "", { icon: "mdi:open-in-new" }));
    refs.pill = create("button", "pill", { type: "button" });
    refs.pillIcon = create("ha-icon");
    refs.pillText = create("span");
    refs.pill.append(refs.pillIcon, refs.pillText);
    refs.titles = create("div", "titles");
    refs.titleLine = create("div", "title-line");
    refs.titleLine.append(refs.name, refs.link);
    refs.modeWrap = create("span", "tipwrap");
    refs.modePill = create("button", "subtitle", {
      type: "button",
      "aria-describedby": "tip-mode",
    });
    refs.modeText = create("span");
    refs.modePill.append(refs.modeText);
    refs.modeTip = create("span", "tip", { role: "tooltip", id: "tip-mode" });
    refs.modeWrap.append(refs.modePill, refs.modeTip);
    refs.titles.append(refs.titleLine, refs.modeWrap);
    refs.head.append(refs.logo, refs.titles, refs.pill);

    refs.banner = create("div", "banner", { role: "status" });
    refs.bannerIcon = create("ha-icon");
    refs.bannerText = create("div", "banner-text");
    refs.bannerTitle = create("div", "banner-title");
    refs.bannerMessage = create("div", "banner-message");
    refs.bannerDetail = create("div", "banner-detail");
    refs.bannerExtra = create("div", "banner-extra");
    refs.bannerText.append(
      refs.bannerTitle,
      refs.bannerMessage,
      refs.bannerDetail,
      refs.bannerExtra,
    );
    refs.banner.append(refs.bannerIcon, refs.bannerText);

    refs.notice = create("div", "notice");
    refs.noticeTitle = create("div", "notice-title");
    refs.noticeText = create("div", "notice-text");
    refs.notice.append(refs.noticeTitle, refs.noticeText);

    refs.body = create("div", "body");

    refs.now = create("div", "now");
    refs.hero = create("button", "hero", { type: "button" });
    refs.heroLabel = create("span", "hero-label");
    refs.heroValue = create("span", "hero-value");
    refs.heroTarget = create("span", "hero-target");
    refs.hero.append(refs.heroLabel, refs.heroValue, refs.heroTarget);
    refs.facts = create("div", "facts");
    refs.setpointRow = this._row(true);
    refs.outsideRow = this._row();
    refs.facts.append(refs.setpointRow.root, refs.outsideRow.root);
    refs.now.append(refs.hero, refs.facts);

    refs.hint = create("p", "mode-note");

    refs.active = create("div", "active");
    refs.boostTag = this._tag("mdi:rocket-launch-outline");
    refs.awayTag = this._tag("mdi:airplane");
    refs.stoveTag = this._tag("mdi:fireplace");
    refs.active.append(refs.boostTag.root, refs.awayTag.root, refs.stoveTag.root);

    refs.controls = create("div", "controls", { role: "group" });
    refs.boostCtl = this._toggle("mdi:rocket-launch-outline", "boost");
    refs.stoveCtl = this._toggle("mdi:fireplace", "stove");
    refs.pauseCtl = create("button", "ctl", { type: "button", "data-action": "pause" });
    refs.pauseIcon = create("ha-icon", "", { icon: "mdi:pause-circle-outline" });
    refs.pauseLabel = create("span", "ctl-label");
    refs.pauseCtl.append(refs.pauseIcon, refs.pauseLabel);
    refs.controls.append(refs.boostCtl.root, refs.stoveCtl.root, refs.pauseCtl);

    refs.confirm = create("div", "confirm", { role: "group" });
    refs.confirmTitle = create("div", "confirm-title");
    refs.confirmText = create("div", "confirm-text");
    refs.confirmActions = create("div", "confirm-actions");
    refs.confirmYes = create("button", "btn", {
      type: "button",
      "data-action": "confirm",
      "data-primary": "",
    });
    refs.confirmNo = create("button", "btn", { type: "button", "data-action": "cancel" });
    refs.confirmActions.append(refs.confirmYes, refs.confirmNo);
    refs.confirm.append(refs.confirmTitle, refs.confirmText, refs.confirmActions);
    refs.confirm.hidden = true;

    refs.error = create("p", "error", { role: "alert" });
    refs.error.hidden = true;

    refs.alarms = create("div", "alarms");
    refs.alarmsTitle = create("div", "alarms-title");
    refs.alarmsList = create("div");
    refs.alarmsMore = create("div", "alarm-more");
    refs.alarms.append(refs.alarmsTitle, refs.alarmsList, refs.alarmsMore);

    refs.body.append(
      refs.now,
      refs.hint,
      refs.active,
      refs.controls,
      refs.confirm,
      refs.error,
      refs.alarms,
    );
    refs.card.append(refs.head, refs.banner, refs.notice, refs.body);
    root.append(style, refs.haCard);

    root.addEventListener("click", (event) => this._onClick(event));
    root.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && this._confirming) {
        this._closeConfirm(true);
      }
    });
  }

  _row(withInfo) {
    const root = create("div", "row");
    const label = create("span", "row-label");
    const line = create("span", "row-line");
    const title = create("span", "row-title");
    line.append(title);
    let info = null;
    let tip = null;
    if (withInfo) {
      info = create("button", "info", { type: "button", "aria-describedby": "tip-reason" });
      info.append(create("ha-icon", "", { icon: "mdi:information-outline" }));
      tip = create("span", "tip", { role: "tooltip", id: "tip-reason" });
      line.append(info, tip);
    }
    const sub = create("button", "row-sub", { type: "button" });
    label.append(line, sub);
    const value = create("button", "row-value", { type: "button" });
    root.append(label, value);
    return { root, title, sub, value, info, tip };
  }

  _tag(icon) {
    const root = create("button", "tag", { type: "button" });
    const iconNode = create("ha-icon", "", { icon });
    const title = create("span", "tag-title");
    const sub = create("span", "tag-sub");
    root.append(iconNode, title, sub);
    return { root, title, sub };
  }

  _toggle(icon, action) {
    const root = create("button", "ctl", { type: "button", role: "switch", "data-action": action });
    const iconNode = create("ha-icon", "", { icon });
    const textNode = create("span", "ctl-text");
    const label = create("span", "ctl-label");
    const state = create("span", "ctl-state");
    textNode.append(label, state);
    root.append(iconNode, textNode);
    return { root, label, state };
  }

  _patch(model) {
    const ui = this._ui;
    const text = model.text;
    setAttr(ui.card, "data-compact", model.compact ? "" : null);
    setText(ui.name, model.name);
    setAttr(ui.controls, "aria-label", text.controls);

    this._patchLink(model);
    show(ui.notice, Boolean(model.notice));
    show(ui.body, !model.notice && !model.unreachable);
    if (model.notice) {
      setText(ui.noticeTitle, model.notice.title);
      setText(ui.noticeText, model.notice.text);
      show(ui.pill, false);
      show(ui.banner, false);
      setAttr(ui.card, "data-severity", null);
      return;
    }

    const status = model.status;
    show(ui.pill, true);
    setAttr(ui.card, "data-severity", status.severity === "ok" ? null : status.severity);
    setAttr(ui.pillIcon, "icon", status.icon);
    setText(ui.pillText, status.label);
    link(ui.pill, status.entity, `${model.name}: ${status.label}`);

    const banner = model.banner;
    show(ui.banner, Boolean(banner));
    if (banner) {
      setAttr(ui.banner, "data-solid", banner.solid ? "" : null);
      setAttr(ui.bannerIcon, "icon", banner.icon);
      setText(ui.bannerTitle, banner.title);
      setText(ui.bannerMessage, banner.message);
      show(ui.bannerMessage, Boolean(banner.message));
      const listHidden = this._config.show_alarms === false;
      const detail = [banner.detail, listHidden ? banner.more : ""].filter(Boolean).join(" · ");
      setText(ui.bannerDetail, detail);
      show(ui.bannerDetail, Boolean(detail));
      setText(ui.bannerExtra, banner.extra);
      show(ui.bannerExtra, Boolean(banner.extra));
    }

    show(ui.now, Boolean(model.room || model.setpoint || model.outside));
    setText(ui.heroLabel, text.room);
    show(ui.hero, Boolean(model.room));
    if (model.room) {
      setText(ui.heroValue, model.room.text);
      setText(ui.heroTarget, model.target ? model.target.text : "");
      link(
        ui.hero,
        model.room.id,
        `${text.room}: ${model.room.text}${model.target ? `, ${model.target.text}` : ""}`,
      );
    }
    this._patchRow(ui.setpointRow, model.setpoint, text.waterSetpoint, model.pump, model.reason);
    this._patchRow(ui.outsideRow, model.outside, text.outside, null, null);
    show(ui.facts, Boolean(model.setpoint || model.outside));

    show(ui.modeWrap, Boolean(model.mode));
    if (model.mode) {
      setText(ui.modeText, model.mode.label);
      link(ui.modePill, model.mode.id, `${text.mode}: ${model.mode.label}`);
      setText(ui.modeTip, model.mode.tip);
      setAttr(ui.modePill, "title", model.mode.tip || null);
      setAttr(ui.modeWrap, "data-tip", model.mode.tip ? "" : null);
      setAttr(ui.modePill, "aria-describedby", model.mode.tip ? "tip-mode" : null);
    }
    setText(ui.hint, model.hint);
    show(ui.hint, Boolean(model.hint));

    this._patchTag(ui.boostTag, model.boost);
    this._patchTag(ui.awayTag, model.away);
    this._patchTag(ui.stoveTag, model.stove);
    show(ui.active, Boolean(model.boost || model.away || model.stove));

    this._patchControls(model);

    const alarms = this._config.show_alarms === false ? [] : model.alarms;
    show(ui.alarms, alarms.length > 0);
    if (alarms.length) this._patchAlarms(model, alarms);

    this._patchConfirm(model);
  }

  _patchLink(model) {
    const ui = this._ui;
    show(ui.link, Boolean(model.url));
    if (model.url) {
      setAttr(ui.link, "href", model.url);
      setAttr(ui.link, "aria-label", model.text.openOvenbird);
      setAttr(ui.link, "title", model.text.openOvenbird);
    }
  }

  _patchRow(row, entity, title, sub, reason) {
    show(row.root, Boolean(entity));
    if (!entity) return;
    setText(row.title, title);
    setText(row.value, entity.text);
    link(row.value, entity.id, `${title}: ${entity.text}`);
    setText(row.sub, sub ? sub.text : "");
    show(row.sub, Boolean(sub));
    if (sub) link(row.sub, sub.id, sub.text);
    if (row.info) {
      show(row.info, Boolean(reason));
      show(row.tip, Boolean(reason));
      if (reason) {
        const detail = reason.note ? `${reason.text}. ${reason.note}` : reason.text;
        setText(row.tip, detail);
        link(row.info, reason.id, `${this._model.text.why}: ${detail}`);
        setAttr(row.info, "title", detail);
      }
    }
  }

  _patchTag(tag, item) {
    show(tag.root, Boolean(item));
    if (!item) return;
    setText(tag.title, item.title);
    setText(tag.sub, item.sub);
    link(tag.root, item.id, item.sub ? `${item.title}, ${item.sub}` : item.title);
  }

  _patchControls(model) {
    const ui = this._ui;
    const text = model.text;
    const config = this._config;
    const all = config.show_controls === true;
    const visible = {
      boost: all && config.show_boost !== false && model.controls.boost,
      stove: all && config.show_wood_stove !== false && model.controls.stove,
      pause: all && config.show_pause !== false && model.controls.pause,
    };
    for (const [key, ctl, label, short] of [
      ["boost", ui.boostCtl, text.boost, text.boost],
      ["stove", ui.stoveCtl, text.stove, text.stoveControl],
    ]) {
      const control = visible[key];
      show(ctl.root, Boolean(control));
      if (!control) continue;
      const busy = this._busy.has(key);
      setText(ctl.label, short);
      setText(ctl.state, control.on ? text.on : text.off);
      setAttr(ctl.root, "aria-checked", control.on ? "true" : "false");
      setAttr(ctl.root, "aria-label", `${label}: ${control.on ? text.on : text.off}`);
      setAttr(ctl.root, "aria-busy", busy ? "true" : null);
      setAttr(ctl.root, "aria-disabled", control.disabled || busy ? "true" : null);
      setAttr(ctl.root, "data-entity-control", control.id);
    }
    const pause = visible.pause;
    show(ui.pauseCtl, Boolean(pause));
    if (pause) {
      setText(ui.pauseLabel, text.pause);
      setAttr(ui.pauseCtl, "aria-label", text.pause);
      setAttr(ui.pauseCtl, "aria-expanded", this._confirming ? "true" : "false");
      setAttr(
        ui.pauseCtl,
        "aria-disabled",
        pause.disabled || this._busy.has("pause") ? "true" : null,
      );
      setAttr(ui.pauseCtl, "data-entity-control", pause.id);
    }
    const count = [visible.boost, visible.stove, visible.pause].filter(Boolean).length;
    show(ui.controls, count > 0);
    this._visibleControls = visible;
  }

  _patchConfirm(model) {
    const ui = this._ui;
    const text = model.text;
    const possible = Boolean(this._visibleControls?.pause) && !this._visibleControls.pause.disabled;
    if (this._confirming && !possible) this._closeConfirm(false);
    show(ui.confirm, this._confirming);
    setText(ui.confirmTitle, text.pauseAsk);
    setText(ui.confirmText, text.pauseExplain);
    setText(ui.confirmYes, text.pauseConfirm);
    setText(ui.confirmNo, text.cancel);
    setAttr(ui.confirm, "aria-label", text.pauseAsk);
    setAttr(ui.confirmYes, "aria-disabled", this._busy.has("pause") ? "true" : null);
    show(ui.error, Boolean(this._error));
    setText(ui.error, this._error);
  }

  _patchAlarms(model, alarms) {
    const ui = this._ui;
    const text = model.text;
    setText(ui.alarmsTitle, text.alarms);
    const shown = alarms.slice(0, MAX_ALARMS);
    while (ui.alarmsList.children.length > shown.length) ui.alarmsList.lastChild.remove();
    while (ui.alarmsList.children.length < shown.length) {
      const root = create("button", "alarm", { type: "button" });
      root.append(create("ha-icon"), create("span", "alarm-title"), create("span", "alarm-sub"));
      ui.alarmsList.append(root);
    }
    const icons = {
      critical: "mdi:alert-circle",
      warning: "mdi:alert",
      info: "mdi:information-outline",
    };
    shown.forEach((item, index) => {
      const [icon, title, sub] = ui.alarmsList.children[index].children;
      const root = ui.alarmsList.children[index];
      setAttr(root, "data-severity", item.severity);
      setAttr(icon, "icon", icons[item.severity] || icons.info);
      setText(title, item.title);
      setText(sub, item.sub);
      show(sub, Boolean(item.sub));
      link(
        root,
        item.entity,
        `${item.severityLabel}: ${item.title}${item.sub ? `, ${item.sub}` : ""}`,
      );
    });
    const rest = alarms.length - shown.length;
    setText(ui.alarmsMore, rest > 0 ? fill(text.moreAlarms, { count: rest }) : "");
    show(ui.alarmsMore, rest > 0);
  }

  _onClick(event) {
    const path = event.composedPath();
    const actionNode = path.find((node) => node.dataset?.action);
    if (actionNode) {
      if (actionNode.getAttribute("aria-disabled") === "true") return;
      this._onAction(actionNode.dataset.action, actionNode);
      return;
    }
    const entityNode = path.find((node) => node.dataset?.entity);
    if (entityNode) {
      this.dispatchEvent(
        new CustomEvent("hass-more-info", {
          detail: { entityId: entityNode.dataset.entity },
          bubbles: true,
          composed: true,
        }),
      );
    }
  }

  _onAction(action, node) {
    if (action === "pause") {
      this._confirming = !this._confirming;
      this._error = "";
      this._patch(this._model);
      if (this._confirming) this._ui.confirmNo.focus();
      return;
    }
    if (action === "cancel") {
      this._closeConfirm(true);
      return;
    }
    if (action === "confirm") {
      this._call("pause", "button", "press", node);
      return;
    }
    const on = node.getAttribute("aria-checked") === "true";
    this._call(action, "switch", on ? "turn_off" : "turn_on", node);
  }

  _closeConfirm(restoreFocus) {
    this._confirming = false;
    if (this._model) this._patch(this._model);
    if (restoreFocus) this._ui.pauseCtl.focus();
  }

  async _call(key, domain, service, node) {
    const entityId =
      key === "pause" ? this._ui.pauseCtl.dataset.entityControl : node.dataset.entityControl;
    if (!entityId || !this._hass || this._busy.has(key)) return;
    this._busy.add(key);
    this._error = "";
    this._patch(this._model);
    try {
      await this._hass.callService(domain, service, { entity_id: entityId });
      if (key === "pause") {
        this._confirming = false;
        this._busy.delete(key);
        this._patch(this._model);
        this._ui.pauseCtl.focus();
        return;
      }
    } catch (error) {
      const message = error?.message || String(error);
      this._error = fill(this._model.text.actionFailed, { message });
    }
    this._busy.delete(key);
    if (this._hass) this._render();
  }
}

if (!customElements.get(CARD_TYPE)) {
  customElements.define("ovenbird-card", OvenbirdCard);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === CARD_TYPE)) {
  window.customCards.push({
    type: CARD_TYPE,
    name: "ovenbird",
    description: STRINGS.en.description,
    preview: true,
    documentationURL: DOCUMENTATION_URL,
  });
}

export { OvenbirdCard, STRINGS, formatDuration, formatAgo };
