import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import {
  CARD_PATH,
  NOW,
  idOf,
  makeHass,
  mount,
  q,
  qa,
  textOf,
  visible,
  withState,
} from "./helpers.js";

let mod;

beforeAll(async () => {
  mod = await import(CARD_PATH);
});

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date", "setInterval", "clearInterval"] });
  vi.setSystemTime(NOW);
});

afterEach(() => {
  vi.useRealTimers();
  document.body.replaceChildren();
});

const alarmItem = (severity, code, message, since = "2026-12-09T09:00:00Z") => ({
  code,
  severity,
  message,
  since,
});

describe("registration", () => {
  it("defines the element and the picker entry once", () => {
    expect(customElements.get("ovenbird-card")).toBeDefined();
    const entries = window.customCards.filter((card) => card.type === "ovenbird-card");
    expect(entries).toHaveLength(1);
    expect(entries[0]).toMatchObject({ name: "ovenbird", preview: true });
    expect(entries[0].description).toBeTruthy();
  });

  it("survives a second evaluation of the module", async () => {
    vi.resetModules();
    await import(`${CARD_PATH}?again=1`);
    expect(window.customCards.filter((card) => card.type === "ovenbird-card")).toHaveLength(1);
    expect(customElements.get("ovenbird-card")).toBe(mod.OvenbirdCard);
  });

  it("works when the card is created before hass and ha-card exist", () => {
    const card = document.createElement("ovenbird-card");
    document.body.append(card);
    card.setConfig({});
    expect(q(card, "ha-card")).not.toBeNull();
    card.hass = makeHass();
    expect(textOf(q(card, ".hero-value"))).toContain("20.8");
  });

  it("offers the card API", () => {
    const card = mount({}, makeHass());
    expect(typeof card.getCardSize()).toBe("number");
    expect(card.getGridOptions()).toMatchObject({ columns: 12, rows: "auto" });
    expect(mod.OvenbirdCard.getStubConfig()).toEqual({});
  });
});

describe("config validation", () => {
  it.each([
    [null, /must be an object/],
    ["text", /must be an object/],
    [{ device_id: 5 }, /"device_id"/],
    [{ device_id: " " }, /"device_id"/],
    [{ name: 3 }, /"name"/],
    [{ compact: "yes" }, /"compact"/],
    [{ show_controls: 1 }, /"show_controls"/],
    [{ show_alarms: "no" }, /"show_alarms"/],
    [{ show_boost: null }, /"show_boost"/],
  ])("rejects %j", (config, message) => {
    const card = document.createElement("ovenbird-card");
    expect(() => card.setConfig(config)).toThrow(message);
  });

  it("accepts the documented options and extra dashboard keys", () => {
    const card = document.createElement("ovenbird-card");
    expect(() =>
      card.setConfig({
        type: "custom:ovenbird-card",
        device_id: "abc",
        name: "Heating",
        compact: true,
        show_controls: false,
        grid_options: { columns: 6 },
      }),
    ).not.toThrow();
  });
});

describe("editor form", () => {
  it("describes a form with a device selector for ovenbird", () => {
    const form = mod.OvenbirdCard.getConfigForm();
    expect(form.schema[2]).toEqual({ name: "url", selector: { text: { type: "url" } } });
    expect(form.schema[0]).toEqual({
      name: "device_id",
      selector: { device: { integration: "ovenbird" } },
    });
    const names = form.schema[3].schema.map((item) => item.name);
    expect(names).toEqual([
      "compact",
      "show_alarms",
      "show_link",
      "show_controls",
      "show_boost",
      "show_wood_stove",
      "show_pause",
    ]);
  });

  it("labels in the language last seen and checks the config", () => {
    mount({}, makeHass());
    const form = mod.OvenbirdCard.getConfigForm();
    expect(form.computeLabel({ name: "show_alarms" })).toBe("Show alarms");
    expect(form.computeHelper({ name: "device_id" })).toContain("more than one");
    mount({}, makeHass({ hass: { language: "nl", locale: { language: "nl" } } }));
    expect(form.computeLabel({ name: "show_alarms" })).toBe("Alarmen tonen");
    expect(() => form.assertConfig({ compact: "x" })).toThrow();
    expect(() => form.assertConfig({ compact: true })).not.toThrow();
  });
});

describe("discovery", () => {
  it("finds entities by translation key whatever their id", () => {
    const hass = makeHass({ device: "weird_ünïcode" });
    const found = mod.discover(hass, undefined);
    expect(found.kind).toBe("ok");
    expect(found.ids.room_temperature).toBe(idOf(hass, "room_temperature"));
  });

  it("ignores other platforms and disabled entities", () => {
    const hass = makeHass();
    hass.entities["sensor.other"] = {
      entity_id: "sensor.other",
      device_id: "other",
      platform: "demo",
      translation_key: "room_temperature",
    };
    hass.entities[idOf(hass, "outside_temperature")].disabled_by = "user";
    const found = mod.discover(hass, undefined);
    expect(found.kind).toBe("ok");
    expect(found.deviceId).toBe("dev1");
    expect(found.ids.outside_temperature).toBeUndefined();
  });

  it("asks to choose between several devices and honours device_id", () => {
    const first = makeHass({ device: "a" });
    const second = makeHass({ device: "b" });
    const hass = {
      ...first,
      entities: { ...first.entities, ...second.entities },
      states: { ...first.states, ...second.states },
    };
    const card = mount({}, hass);
    expect(visible(q(card, ".notice"))).toBe(true);
    expect(textOf(q(card, ".notice"))).toContain("More than one ovenbird");
    expect(visible(q(card, ".body"))).toBe(false);
    card.setConfig({ device_id: "b" });
    expect(visible(q(card, ".notice"))).toBe(false);
    expect(q(card, ".hero").dataset.entity).toBe(idOf(second, "room_temperature"));
  });

  it("shows a calm notice without ovenbird or with an unknown device", () => {
    const empty = { ...makeHass(), entities: {}, states: {} };
    const card = mount({}, empty);
    expect(textOf(q(card, ".notice"))).toContain("No ovenbird found");
    card.setConfig({ device_id: "nope" });
    expect(textOf(q(card, ".notice"))).toContain("No ovenbird found");
    card.hass = makeHass();
    expect(textOf(q(card, ".notice"))).toContain("was not found");
  });

  it("copes with hass without entities", () => {
    const card = mount({}, { states: {}, language: "en" });
    expect(textOf(q(card, ".notice"))).toContain("No ovenbird found");
  });
});

describe("header status", () => {
  it("says all fine", () => {
    const card = mount({ name: "Heating" }, makeHass());
    expect(textOf(q(card, ".name"))).toBe("Heating");
    expect(textOf(q(card, ".pill"))).toBe("All fine");
    expect(visible(q(card, ".banner"))).toBe(false);
    expect(q(card, ".card").dataset.severity).toBeUndefined();
  });

  it("defaults the name to ovenbird", () => {
    expect(textOf(q(mount({}, makeHass()), ".name"))).toBe("ovenbird");
  });

  it("shows a warning alarm with its message and age", () => {
    const hass = makeHass({
      states: {
        alarm: [
          "on",
          { critical: false, alarms: [alarmItem("warning", "low_flow", "Flow is low")] },
        ],
        active_alarms: ["1", { alarms: [alarmItem("warning", "low_flow", "Flow is low")] }],
      },
    });
    const card = mount({}, hass);
    expect(textOf(q(card, ".pill"))).toBe("Attention");
    expect(q(card, ".card").dataset.severity).toBe("warning");
    const banner = q(card, ".banner");
    expect(visible(banner)).toBe(true);
    expect(textOf(banner)).toContain("Low water flow");
    expect(textOf(banner)).toContain("Flow is low");
    expect(banner.dataset.solid).toBeUndefined();
    expect(q(card, ".pill").dataset.entity).toBe(idOf(hass, "alarm"));
  });

  it("shows a critical alarm with a health problem as one banner and a count", () => {
    const alarms = [
      alarmItem("warning", "low_flow", "Flow is low"),
      alarmItem("critical", "pump_error", "Pump error E12"),
    ];
    const card = mount(
      {},
      makeHass({
        states: {
          alarm: ["on", { critical: true, alarms }],
          active_alarms: ["2", { alarms }],
          health_problem: ["on", { reason: "mqtt: disconnected" }],
        },
      }),
    );
    expect(q(card, ".card").dataset.severity).toBe("error");
    expect(q(card, ".banner").dataset.solid).toBe("");
    expect(textOf(q(card, ".banner-title"))).toBe("Pump error");
    expect(visible(q(card, ".banner-detail"))).toBe(true);
    expect(textOf(q(card, ".banner-detail"))).not.toContain("more");
    const titles = qa(card, ".alarm").map((item) => textOf(item.querySelector(".alarm-title")));
    expect(titles).toEqual(["ovenbird is not ready", "Low water flow"]);
    expect(textOf(q(card, ".alarm-sub"))).toBe("mqtt: disconnected");
    expect(textOf(q(card, ".alarms-title"))).toBe("Also active");
  });

  it("keeps the count in the banner when the list is switched off", () => {
    const alarms = [
      alarmItem("warning", "low_flow", "Flow is low"),
      alarmItem("critical", "pump_error", "Pump error E12"),
    ];
    const card = mount(
      { show_alarms: false },
      makeHass({
        states: {
          alarm: ["on", { critical: true, alarms }],
          active_alarms: ["2", { alarms }],
          health_problem: ["on", { reason: "mqtt: disconnected" }],
        },
      }),
    );
    expect(textOf(q(card, ".banner-detail"))).toContain("2 more");
    expect(visible(q(card, ".alarms"))).toBe(false);
  });

  it("does not repeat the banner alarm in the list", () => {
    const alarms = [alarmItem("warning", "low_flow", "Flow is low")];
    const card = mount(
      {},
      makeHass({
        states: { alarm: ["on", { alarms }], active_alarms: ["1", { alarms }] },
      }),
    );
    expect(textOf(q(card, ".banner-title"))).toBe("Low water flow");
    expect(visible(q(card, ".alarms"))).toBe(false);
    const more = [...alarms, alarmItem("info", "stove_mode", "Stove")];
    card.hass = makeHass({
      states: { alarm: ["on", { alarms }], active_alarms: ["2", { alarms: more }] },
    });
    expect(qa(card, ".alarm")).toHaveLength(1);
    expect(textOf(q(card, ".alarm-title"))).toBe("Wood stove mode");
  });

  it("shows a health problem with its reason", () => {
    const card = mount(
      {},
      makeHass({ states: { health_problem: ["on", { reason: "heishamon: dead" }] } }),
    );
    expect(textOf(q(card, ".banner-title"))).toBe("ovenbird is not ready");
    expect(textOf(q(card, ".banner-message"))).toBe("heishamon: dead");
    expect(q(card, ".card").dataset.severity).toBe("error");
  });

  it("uses a generic text for a health problem without reason", () => {
    const card = mount({}, makeHass({ states: { health_problem: ["on", { reason: null }] } }));
    expect(textOf(q(card, ".banner-message"))).toContain("says that it is not ready");
  });

  it("does not raise the status for info alarms", () => {
    const alarms = [alarmItem("info", "stove_mode", "Stove")];
    const card = mount({}, makeHass({ states: { active_alarms: ["1", { alarms }] } }));
    expect(textOf(q(card, ".pill"))).toBe("All fine");
    expect(qa(card, ".alarm")).toHaveLength(1);
  });

  it("shows unreachable with the time since and blocks the controls", () => {
    const hass = makeHass({
      states: {
        connectivity: [
          "off",
          { unreachable_since: "2026-12-09T11:20:00Z", problem: "cannot connect" },
        ],
        room_temperature: ["unavailable", {}],
        boost: ["unavailable", {}],
        control: ["unavailable", {}],
      },
    });
    const card = mount({ show_controls: true }, hass);
    expect(textOf(q(card, ".pill"))).toBe("Unreachable");
    expect(q(card, ".card").dataset.severity).toBe("error");
    const banner = q(card, ".banner");
    expect(banner.dataset.solid).toBe("");
    expect(textOf(banner)).toContain("ovenbird cannot be reached");
    expect(textOf(banner)).toContain("since 11:20");
    expect(textOf(banner)).toContain("40 minutes ago");
    expect(textOf(banner)).not.toContain("cannot connect");
    expect(textOf(banner)).not.toContain("Home Assistant has not heard");
    expect(textOf(banner)).toBe(
      "ovenbird cannot be reachedNo contact since 11:20 (40 minutes ago).",
    );
    expect(textOf(q(card, ".hero-value"))).toBe("–");
    expect(q(card, '[data-action="boost"]').getAttribute("aria-disabled")).toBe("true");
  });

  it("hides the body while unreachable so only the problem shows", () => {
    const card = mount({}, makeHass({ states: { connectivity: ["off", {}] } }));
    expect(visible(q(card, ".body"))).toBe(false);
    expect(visible(q(card, ".banner"))).toBe(true);
    card.hass = withState(card.hass, "connectivity", "on");
    expect(visible(q(card, ".body"))).toBe(true);
    expect(visible(q(card, ".banner"))).toBe(false);
  });

  it("shows the technical reason only when it adds something", () => {
    const build = (problem) =>
      mount({}, makeHass({ states: { connectivity: ["off", { problem }] } }));
    expect(visible(q(build("cannot connect"), ".banner-extra"))).toBe(false);
    expect(visible(q(build("Cannot connect."), ".banner-extra"))).toBe(false);
    expect(textOf(q(build("TLS certificate rejected"), ".banner-extra"))).toBe(
      "TLS certificate rejected",
    );
  });

  it("handles unreachable without a time", () => {
    const card = mount(
      {},
      makeHass({ states: { connectivity: ["off", { unreachable_since: null }] } }),
    );
    expect(textOf(q(card, ".banner-message"))).toContain("cannot reach ovenbird");
  });

  it("says no data when the connection sensor is unavailable", () => {
    const card = mount({}, makeHass({ states: { connectivity: ["unavailable", {}] } }));
    expect(textOf(q(card, ".pill"))).toBe("No data");
    expect(textOf(q(card, ".banner-title"))).toBe("No data from ovenbird");
  });

  it("works without the status entities", () => {
    const card = mount({}, makeHass({ omit: ["connectivity", "health_problem", "alarm"] }));
    expect(textOf(q(card, ".pill"))).toBe("All fine");
  });
});

describe("now", () => {
  it("shows the room as the hero with target, water, pump and outside", () => {
    const hass = makeHass();
    const card = mount({}, hass);
    expect(textOf(q(card, ".hero-value"))).toBe("20.8\u00a0°C");
    expect(textOf(q(card, ".hero-target"))).toBe("Target 21.0\u00a0°C");
    const rows = qa(card, ".row");
    expect(textOf(rows[0])).toContain("Water setpoint");
    expect(textOf(rows[0])).toContain("38.4\u00a0°C");
    expect(textOf(rows[0])).toContain("Pump reports 38.0\u00a0°C");
    expect(textOf(rows[1])).toContain("Outside");
    expect(textOf(rows[1])).toContain("4.5\u00a0°C");
    expect(q(card, ".reason")).toBeNull();
  });

  it("puts the reason in a tooltip behind an info icon next to the water setpoint", () => {
    const hass = makeHass();
    const card = mount({}, hass);
    const info = q(card, ".info");
    expect(visible(info)).toBe(true);
    expect(info.querySelector("ha-icon").getAttribute("icon")).toBe("mdi:information-outline");
    const tip = q(card, "#tip-reason");
    expect(tip.getAttribute("role")).toBe("tooltip");
    expect(textOf(tip)).toBe("Following the outside temperature");
    expect(info.getAttribute("aria-describedby")).toBe("tip-reason");
    expect(info.getAttribute("aria-label")).toContain("Following the outside temperature");
    expect(info.getAttribute("title")).toBe("Following the outside temperature");
    expect(qa(card, ".row")[0].contains(info)).toBe(true);
    expect(qa(card, ".row")[1].querySelector(".info")).toBeNull();
  });

  it("opens more info of the reason entity from the info icon", () => {
    const hass = makeHass();
    const card = mount({}, hass);
    const seen = [];
    document.body.addEventListener("hass-more-info", (event) => seen.push(event.detail.entityId));
    q(card, ".info").click();
    expect(seen).toEqual([idOf(hass, "decision_reason")]);
  });

  it("adds the explanation in English only", () => {
    const states = { decision_reason: ["room_feedback", { note: "Room is 0.4 K under target." }] };
    const english = mount({}, makeHass({ states }));
    expect(textOf(q(english, "#tip-reason"))).toBe(
      "Adjusting to the room temperature. Room is 0.4 K under target.",
    );
    const dutch = mount(
      {},
      makeHass({ states, hass: { language: "nl", locale: { language: "nl" } } }),
    );
    expect(textOf(q(dutch, "#tip-reason"))).toBe("Stuurt bij op de kamertemperatuur");
  });

  it("shows an unknown reason code as it is and no icon without a usable reason", () => {
    const card = mount({}, makeHass({ states: { decision_reason: ["brand_new", {}] } }));
    expect(textOf(q(card, "#tip-reason"))).toBe("brand_new");
    card.hass = withState(card.hass, "decision_reason", "unknown");
    expect(visible(q(card, ".info"))).toBe(false);
    const none = mount({}, makeHass({ omit: ["decision_reason"] }));
    expect(visible(q(none, ".info"))).toBe(false);
  });

  it("shows dashes for unavailable and unknown values", () => {
    const card = mount(
      {},
      makeHass({
        states: {
          room_temperature: ["unavailable", {}],
          room_target: ["unknown", {}],
          water_setpoint: ["not a number", {}],
        },
      }),
    );
    expect(textOf(q(card, ".hero-value"))).toBe("–");
    expect(textOf(q(card, ".hero-target"))).toBe("Target –");
    expect(textOf(qa(card, ".row")[0])).toContain("–");
  });

  it("hides rows whose entity is missing", () => {
    const card = mount(
      {},
      makeHass({
        omit: ["pump_water_target", "outside_temperature", "room_target", "decision_reason"],
      }),
    );
    expect(visible(qa(card, ".row")[1])).toBe(false);
    expect(visible(q(card, ".row-sub"))).toBe(false);
    expect(textOf(q(card, ".hero-target"))).toBe("");
    expect(visible(q(card, ".reason"))).toBe(false);
  });

  it("hides the hero and the fact rows when nothing is there", () => {
    const card = mount(
      {},
      makeHass({
        omit: ["room_temperature", "water_setpoint", "outside_temperature"],
      }),
    );
    expect(visible(q(card, ".hero"))).toBe(false);
    expect(visible(q(card, ".now"))).toBe(false);
  });

  it("uses the display precision of the entity registry", () => {
    const hass = makeHass();
    hass.entities[idOf(hass, "outside_temperature")].display_precision = 0;
    const card = mount({}, hass);
    expect(textOf(qa(card, ".row")[1])).toContain("5 °C");
  });

  it("converts nothing and uses the unit of the entity", () => {
    const card = mount(
      {},
      makeHass({ states: { room_temperature: ["69.4", { unit_of_measurement: "°F" }] } }),
    );
    expect(textOf(q(card, ".hero-value"))).toBe("69.4 °F");
  });
});

describe("mode", () => {
  const pill = (card) => q(card, ".subtitle");

  it("shows only the mode as a subtitle under the name when sending", () => {
    const card = mount({}, makeHass());
    expect(textOf(pill(card))).toBe("Automatic");
    const head = q(card, ".head");
    expect([...head.children].map((node) => node.className)).toEqual(["logo", "titles", "pill"]);
    expect(q(card, ".titles").contains(pill(card))).toBe(true);
    expect(q(card, ".titles .name")).not.toBeNull();
    expect(qa(card, ".pill")).toHaveLength(1);
    expect(pill(card).tabIndex).toBe(0);
    expect(q(card, ".send-line")).toBeNull();
    expect(q(card, ".mode-line")).toBeNull();
    expect(textOf(q(card, "#tip-mode"))).toBe("ovenbird sends its values to the heat pump.");
  });

  it("says not sending inside the pill when automatic does not send", () => {
    const card = mount({}, makeHass({ states: { publishing: ["off", {}] } }));
    expect(textOf(pill(card))).toBe("Not sending");
    expect(textOf(q(card, "#tip-mode"))).toContain("not sending to the heat pump right now");
    expect(q(card, ".card").dataset.severity).toBeUndefined();
  });

  it("needs no extra text for shadow and keeps the longer note in the tooltip", () => {
    const card = mount(
      {},
      makeHass({
        states: { control_mode: ["shadow", {}], publishing: ["off", { refusals: ["x"] }] },
      }),
    );
    expect(textOf(pill(card))).toBe("Shadow");
    expect(textOf(q(card, "#tip-mode"))).toContain("heat pump keeps its own settings");
    expect(pill(card).getAttribute("aria-describedby")).toBe("tip-mode");
    expect(q(card, ".card").dataset.severity).toBeUndefined();
  });

  it("opens more info of the mode entity", () => {
    const hass = makeHass();
    const card = mount({}, hass);
    const seen = [];
    document.body.addEventListener("hass-more-info", (event) => seen.push(event.detail.entityId));
    pill(card).click();
    expect(seen).toEqual([idOf(hass, "control_mode")]);
  });

  it.each([
    ["paused", "keeps deciding but sends nothing"],
    ["manual", "Only the values you set"],
    ["off", "does not decide"],
  ])("explains %s in the tooltip", (mode, note) => {
    const card = mount({}, makeHass({ states: { control_mode: [mode, {}] } }));
    expect(textOf(q(card, "#tip-mode"))).toContain(note);
  });

  it("is absent for unknown or missing mode and while unreachable", () => {
    const card = mount({}, makeHass({ states: { control_mode: ["unknown", {}] } }));
    expect(visible(q(card, ".tipwrap"))).toBe(false);
    card.hass = makeHass({ omit: ["control_mode", "publishing"] });
    expect(visible(q(card, ".tipwrap"))).toBe(false);
    card.hass = makeHass({ states: { connectivity: ["off", {}] } });
    expect(visible(q(card, ".tipwrap"))).toBe(false);
  });

  it("does not repeat the sending line anywhere", () => {
    const card = mount({}, makeHass());
    expect(card.shadowRoot.innerHTML).not.toContain("send-line");
  });
});

describe("active things", () => {
  it("shows nothing when nothing is active", () => {
    const card = mount({}, makeHass());
    expect(visible(q(card, ".active"))).toBe(false);
  });

  it("shows a boost with end time and the time left", () => {
    const hass = makeHass({
      states: {
        boost: ["on", {}],
        boost_end: ["2026-12-09T13:20:00Z", { remaining_s: 4800 }],
      },
    });
    const card = mount({}, hass);
    const tags = qa(card, ".tag");
    expect(visible(tags[0])).toBe(true);
    expect(textOf(tags[0])).toContain("Boost until 13:20");
    expect(textOf(tags[0])).toContain("1 hr 20 min left");
    expect(tags[0].dataset.entity).toBe(idOf(hass, "boost_end"));
  });

  it("counts the boost down on the timer without a new hass", () => {
    const card = mount(
      {},
      makeHass({ states: { boost: ["on", {}], boost_end: ["2026-12-09T13:20:00Z", {}] } }),
    );
    expect(textOf(qa(card, ".tag")[0])).toContain("1 hr 20 min left");
    vi.setSystemTime(new Date("2026-12-09T12:50:00Z"));
    vi.advanceTimersByTime(30000);
    expect(textOf(qa(card, ".tag")[0])).toContain("30 min left");
  });

  it("falls back to the seconds left when the end is unknown", () => {
    const card = mount(
      {},
      makeHass({ states: { boost: ["on", {}], boost_end: ["unknown", { remaining_s: 900 }] } }),
    );
    expect(textOf(qa(card, ".tag")[0])).toContain("Boost is running");
    expect(textOf(qa(card, ".tag")[0])).toContain("15 min left");
  });

  it("shows away with the end moment and the warm up phase", () => {
    const card = mount(
      {},
      makeHass({
        states: {
          away: ["on", { phase: "returning" }],
          away_end: ["2026-12-12T18:00:00Z", {}],
        },
      }),
    );
    const tag = qa(card, ".tag")[1];
    expect(textOf(tag)).toContain("Away until Sat, Dec 12 at 18:00");
    expect(textOf(tag)).toContain("Warming up for your return");
  });

  it("names tomorrow", () => {
    const card = mount(
      {},
      makeHass({ states: { away: ["on", {}], away_end: ["2026-12-10T08:30:00Z", {}] } }),
    );
    expect(textOf(qa(card, ".tag")[1])).toContain("Away until Tomorrow at 08:30");
  });

  it("falls back to the until attribute of the away sensor", () => {
    const card = mount(
      {},
      makeHass({
        states: { away: ["on", { until: "2026-12-09T20:00:00Z" }], away_end: ["unknown", {}] },
      }),
    );
    expect(textOf(qa(card, ".tag")[1])).toContain("Away until 20:00");
  });

  it("shows wood stove mode", () => {
    const card = mount({}, makeHass({ states: { wood_stove: ["on", {}] } }));
    expect(textOf(qa(card, ".tag")[2])).toContain("Wood stove mode is on");
  });

  it("honours the time zone of the server setting", () => {
    const hass = makeHass({
      states: { away: ["on", {}], away_end: ["2026-12-09T23:30:00Z", {}] },
      hass: {
        locale: { language: "en", time_format: "24", time_zone: "server" },
        config: { time_zone: "Europe/Amsterdam" },
      },
    });
    const card = mount({}, hass);
    expect(textOf(qa(card, ".tag")[1])).toContain("Away until Tomorrow at 00:30");
  });

  it("honours a 12 hour clock", () => {
    const hass = makeHass({
      states: { away: ["on", {}], away_end: ["2026-12-09T18:00:00Z", {}] },
      hass: { locale: { language: "en", time_format: "12", time_zone: "local" } },
    });
    const card = mount({}, hass);
    expect(textOf(qa(card, ".tag")[1])).toMatch(/6:00\s?PM/);
  });
});

describe("controls", () => {
  it("shows boost, wood stove and pause with accessible names", () => {
    const card = mount({ show_controls: true }, makeHass());
    const boost = q(card, '[data-action="boost"]');
    expect(boost.getAttribute("role")).toBe("switch");
    expect(boost.getAttribute("aria-checked")).toBe("false");
    expect(boost.getAttribute("aria-label")).toBe("Boost: Off");
    expect(q(card, '[data-action="stove"]').getAttribute("aria-label")).toBe(
      "Wood stove mode: Off",
    );
    expect(q(card, '[data-action="pause"]').getAttribute("aria-label")).toBe("Pause");
    expect(q(card, ".controls").getAttribute("aria-label")).toBe("Controls");
  });

  it("reflects the switch state", () => {
    const card = mount(
      { show_controls: true },
      makeHass({ states: { boost: ["on", {}], wood_stove: ["on", {}] } }),
    );
    expect(q(card, '[data-action="boost"]').getAttribute("aria-checked")).toBe("true");
    expect(q(card, '[data-action="stove"]').getAttribute("aria-checked")).toBe("true");
  });

  it("turns boost on and off through the switch entity", async () => {
    const hass = makeHass();
    hass.callService = vi.fn().mockResolvedValue(undefined);
    const card = mount({ show_controls: true }, hass);
    q(card, '[data-action="boost"]').click();
    expect(hass.callService).toHaveBeenCalledWith("switch", "turn_on", {
      entity_id: idOf(hass, "boost"),
    });
    await Promise.resolve();
    card.hass = withState(hass, "boost", "on");
    q(card, '[data-action="boost"]').click();
    expect(hass.callService).toHaveBeenLastCalledWith("switch", "turn_off", {
      entity_id: idOf(hass, "boost"),
    });
  });

  it("turns wood stove mode on and off", () => {
    const hass = makeHass({ states: { wood_stove: ["on", {}] } });
    hass.callService = vi.fn().mockResolvedValue(undefined);
    const card = mount({ show_controls: true }, hass);
    q(card, '[data-action="stove"]').click();
    expect(hass.callService).toHaveBeenCalledWith("switch", "turn_off", {
      entity_id: idOf(hass, "wood_stove"),
    });
  });

  it("ignores a second tap while a call runs and shows it as busy", async () => {
    let finish;
    const hass = makeHass();
    hass.callService = vi.fn(() => new Promise((resolve) => (finish = resolve)));
    const card = mount({ show_controls: true }, hass);
    const boost = q(card, '[data-action="boost"]');
    boost.click();
    boost.click();
    expect(hass.callService).toHaveBeenCalledTimes(1);
    expect(boost.getAttribute("aria-busy")).toBe("true");
    finish();
    await vi.waitFor(() => expect(boost.getAttribute("aria-busy")).toBeNull());
  });

  it("shows the reason when an action fails and clears it on the next try", async () => {
    const hass = makeHass();
    hass.callService = vi
      .fn()
      .mockRejectedValueOnce(new Error("ovenbird cannot do this now: away is set"))
      .mockResolvedValue(undefined);
    const card = mount({ show_controls: true }, hass);
    q(card, '[data-action="boost"]').click();
    await vi.waitFor(() => expect(visible(q(card, ".error"))).toBe(true));
    expect(textOf(q(card, ".error"))).toBe(
      "That did not work: ovenbird cannot do this now: away is set",
    );
    q(card, '[data-action="boost"]').click();
    await vi.waitFor(() => expect(visible(q(card, ".error"))).toBe(false));
  });

  it("disables controls of unavailable entities and does not call them", () => {
    const hass = makeHass({ states: { boost: ["unavailable", {}] } });
    hass.callService = vi.fn();
    const card = mount({ show_controls: true }, hass);
    const boost = q(card, '[data-action="boost"]');
    expect(boost.getAttribute("aria-disabled")).toBe("true");
    boost.click();
    expect(hass.callService).not.toHaveBeenCalled();
  });

  it("hides controls of missing entities", () => {
    const card = mount(
      { show_controls: true },
      makeHass({ omit: ["boost", "wood_stove", "control"] }),
    );
    expect(visible(q(card, ".controls"))).toBe(false);
    expect(card.getCardSize()).toBeGreaterThan(0);
  });

  it("hides every control with show_controls false", () => {
    const card = mount({ show_controls: false }, makeHass());
    expect(visible(q(card, ".controls"))).toBe(false);
  });

  it.each([
    ["show_boost", "boost"],
    ["show_wood_stove", "stove"],
    ["show_pause", "pause"],
  ])("hides one control with %s false", (option, action) => {
    const card = mount({ show_controls: true, [option]: false }, makeHass());
    expect(visible(q(card, `[data-action="${action}"]`))).toBe(false);
    const others = ["boost", "stove", "pause"].filter((name) => name !== action);
    for (const other of others) expect(visible(q(card, `[data-action="${other}"]`))).toBe(true);
  });

  it("hides the pause control while paused and says how to resume", () => {
    const card = mount(
      { show_controls: true },
      makeHass({ states: { control_mode: ["paused", {}] } }),
    );
    expect(visible(q(card, '[data-action="pause"]'))).toBe(false);
    expect(textOf(q(card, ".mode-note"))).toBe("Resume with the Control switch.");
  });

  it("disables pause when the button is unavailable", () => {
    const card = mount(
      { show_controls: true },
      makeHass({ states: { control: ["unavailable", {}] } }),
    );
    expect(q(card, '[data-action="pause"]').getAttribute("aria-disabled")).toBe("true");
    q(card, '[data-action="pause"]').click();
    expect(visible(q(card, ".confirm"))).toBe(false);
  });
});

describe("pause confirmation", () => {
  const open = (hass) => {
    const card = mount({ show_controls: true }, hass);
    q(card, '[data-action="pause"]').click();
    return card;
  };

  it("asks inside the card and moves focus to cancel", () => {
    const card = open(makeHass());
    const confirm = q(card, ".confirm");
    expect(visible(confirm)).toBe(true);
    expect(textOf(confirm)).toContain("Pause ovenbird?");
    expect(textOf(confirm)).toContain("Resume it with the Control switch");
    expect(q(card, '[data-action="pause"]').getAttribute("aria-expanded")).toBe("true");
    expect(card.shadowRoot.activeElement).toBe(q(card, '[data-action="cancel"]'));
  });

  it("does not call anything before the confirmation", () => {
    const hass = makeHass();
    hass.callService = vi.fn();
    open(hass);
    expect(hass.callService).not.toHaveBeenCalled();
  });

  it("turns the control switch off on confirm and closes", async () => {
    const hass = makeHass();
    hass.callService = vi.fn().mockResolvedValue(undefined);
    const card = open(hass);
    q(card, '[data-action="confirm"]').click();
    expect(hass.callService).toHaveBeenCalledWith("switch", "turn_off", {
      entity_id: idOf(hass, "control"),
    });
    await vi.waitFor(() => expect(visible(q(card, ".confirm"))).toBe(false));
    expect(card.shadowRoot.activeElement).toBe(q(card, '[data-action="pause"]'));
  });

  it("cancels with the button and with Escape, returning focus", () => {
    const card = open(makeHass());
    q(card, '[data-action="cancel"]').click();
    expect(visible(q(card, ".confirm"))).toBe(false);
    expect(card.shadowRoot.activeElement).toBe(q(card, '[data-action="pause"]'));
    q(card, '[data-action="pause"]').click();
    q(card, ".confirm").dispatchEvent(
      new KeyboardEvent("keydown", { key: "Escape", bubbles: true, composed: true }),
    );
    expect(visible(q(card, ".confirm"))).toBe(false);
  });

  it("toggles with the pause control itself", () => {
    const card = open(makeHass());
    q(card, '[data-action="pause"]').click();
    expect(visible(q(card, ".confirm"))).toBe(false);
  });

  it("stays open across hass updates", () => {
    const hass = makeHass();
    const card = open(hass);
    card.hass = withState(hass, "room_temperature", "21.2");
    expect(visible(q(card, ".confirm"))).toBe(true);
    expect(card.shadowRoot.activeElement).toBe(q(card, '[data-action="cancel"]'));
    expect(textOf(q(card, ".hero-value"))).toContain("21.2");
  });

  it("closes when pausing becomes impossible", () => {
    const hass = makeHass();
    const card = open(hass);
    card.hass = withState(hass, "control_mode", "paused");
    expect(visible(q(card, ".confirm"))).toBe(false);
  });

  it("shows a failure and keeps the question open", async () => {
    const hass = makeHass();
    hass.callService = vi.fn().mockRejectedValue(new Error("refused"));
    const card = open(hass);
    q(card, '[data-action="confirm"]').click();
    await vi.waitFor(() => expect(visible(q(card, ".error"))).toBe(true));
    expect(textOf(q(card, ".error"))).toContain("refused");
  });

  it("has no resume control anywhere", () => {
    const card = open(makeHass({ states: { control_mode: ["paused", {}] } }));
    expect(card.shadowRoot.innerHTML.toLowerCase()).not.toContain('data-action="resume"');
  });
});

describe("read-only default", () => {
  it("hides all controls and the pause question by default", () => {
    const card = mount({}, makeHass());
    expect(visible(q(card, ".controls"))).toBe(false);
    expect(visible(q(card, ".confirm"))).toBe(false);
    expect(visible(q(card, ".card"))).toBe(true);
  });

  it("hides controls with show_controls false as well", () => {
    expect(visible(q(mount({ show_controls: false }, makeHass()), ".controls"))).toBe(false);
  });

  it("shows the controls with show_controls true", () => {
    const card = mount({ show_controls: true }, makeHass());
    expect(visible(q(card, ".controls"))).toBe(true);
    expect(visible(q(card, '[data-action="pause"]'))).toBe(true);
  });

  it("keeps the active rows visible without controls", () => {
    const card = mount(
      {},
      makeHass({
        states: {
          boost: ["on", {}],
          boost_end: ["2026-12-09T13:20:00Z", {}],
          away: ["on", {}],
          away_end: ["2026-12-12T18:00:00Z", {}],
          wood_stove: ["on", {}],
        },
      }),
    );
    expect(qa(card, ".tag").every(visible)).toBe(true);
    expect(visible(q(card, ".controls"))).toBe(false);
  });

  it("is smaller without controls", () => {
    const quiet = mount({}, makeHass()).getCardSize();
    expect(mount({ show_controls: true }, makeHass()).getCardSize()).toBeGreaterThan(quiet);
  });

  it("says to resume with the Control switch next to the link when paused", () => {
    const card = mount({}, makeHass({ states: { control_mode: ["paused", {}] } }));
    expect(textOf(q(card, ".mode-note"))).toBe("Resume with the Control switch.");
    const dutch = mount(
      {},
      makeHass({
        states: { control_mode: ["paused", {}] },
        hass: { language: "nl", locale: { language: "nl" } },
      }),
    );
    expect(textOf(q(dutch, ".mode-note"))).toBe("Hervat met de schakelaar Regeling.");
  });
});

describe("link to ovenbird", () => {
  const withDevice = (url) => {
    const hass = makeHass();
    hass.devices = { dev1: { id: "dev1", configuration_url: url } };
    return hass;
  };

  it("uses the configuration url of the device", () => {
    const card = mount({}, withDevice("http://ovenbird.local:8080"));
    const link = q(card, ".link");
    expect(visible(link)).toBe(true);
    expect(link.getAttribute("href")).toBe("http://ovenbird.local:8080");
    expect(link.getAttribute("target")).toBe("_blank");
    expect(link.getAttribute("rel")).toBe("noopener noreferrer");
    expect(textOf(link)).toBe("");
    expect(link.getAttribute("aria-label")).toBe("Open ovenbird");
    expect(link.getAttribute("title")).toBe("Open ovenbird");
    expect(q(card, ".head").contains(link)).toBe(true);
    expect(q(card, ".foot")).toBeNull();
    expect(link.querySelector("ha-icon").getAttribute("icon")).toBe("mdi:open-in-new");
    expect(link.tabIndex).toBe(0);
  });

  it("prefers the url option over the device", () => {
    const card = mount({ url: "https://ovenbird.example.org/app" }, withDevice("http://x:1"));
    expect(q(card, ".link").getAttribute("href")).toBe("https://ovenbird.example.org/app");
  });

  it("treats an empty url option as not set", () => {
    const card = mount({ url: "" }, withDevice("http://x:1"));
    expect(q(card, ".link").getAttribute("href")).toBe("http://x:1");
  });

  it("shows no link without a url or device address", () => {
    const card = mount({}, makeHass());
    expect(visible(q(card, ".link"))).toBe(false);
    card.hass = withDevice("not a url");
    expect(visible(q(card, ".link"))).toBe(false);
  });

  it("hides the link with show_link false", () => {
    const card = mount({ show_link: false }, withDevice("http://x:1"));
    expect(visible(q(card, ".link"))).toBe(false);
  });

  it.each(["ftp://x", "javascript:alert(1)", "ovenbird.local", 5])("rejects url %j", (url) => {
    const card = document.createElement("ovenbird-card");
    expect(() => card.setConfig({ url })).toThrow(/"url"/);
  });

  it("rejects a non boolean show_link", () => {
    const card = document.createElement("ovenbird-card");
    expect(() => card.setConfig({ show_link: "yes" })).toThrow(/"show_link"/);
  });

  it("is shown while unreachable and in compact mode", () => {
    const hass = withDevice("http://x:1");
    hass.states[idOf(hass, "connectivity")] = {
      state: "off",
      attributes: { unreachable_since: "2026-12-09T11:20:00Z" },
    };
    const card = mount({}, hass);
    expect(visible(q(card, ".body"))).toBe(false);
    expect(visible(q(card, ".link"))).toBe(true);
    const compact = mount({ compact: true }, withDevice("http://x:1"));
    expect(visible(q(compact, ".link"))).toBe(true);
  });

  it("does not open a more info dialog when clicked", () => {
    const card = mount({}, withDevice("http://x:1"));
    const spy = vi.fn();
    document.body.addEventListener("hass-more-info", spy);
    q(card, ".link").addEventListener("click", (event) => event.preventDefault());
    q(card, ".link").click();
    expect(spy).not.toHaveBeenCalled();
  });

  it("is labelled in Dutch", () => {
    const hass = makeHass({ hass: { language: "nl", locale: { language: "nl" } } });
    hass.devices = { dev1: { configuration_url: "http://x:1" } };
    expect(q(mount({}, hass), ".link").getAttribute("aria-label")).toBe("Open ovenbird");
  });

  it("offers url and show_link in the editor with helper text in both languages", () => {
    mount({}, makeHass());
    const form = mod.OvenbirdCard.getConfigForm();
    expect(form.computeLabel({ name: "url" })).toBe("Address of the ovenbird app");
    expect(form.computeHelper({ name: "url" })).toContain("your browser can reach");
    expect(form.computeLabel({ name: "show_link" })).toBe("Show the link to ovenbird");
    expect(form.computeLabel({ name: "show_controls" })).toContain("off by default");
    mount({}, makeHass({ hass: { language: "nl", locale: { language: "nl" } } }));
    expect(form.computeHelper({ name: "url" })).toContain("jouw browser");
    expect(form.computeLabel({ name: "show_link" })).toBe("Link naar ovenbird tonen");
  });
});

describe("alarms", () => {
  const alarms = [
    alarmItem("info", "stove_mode", "Stove", "2026-12-09T11:59:30Z"),
    alarmItem("critical", "pump_error", "Pump error E12", "2026-12-09T10:00:00Z"),
    alarmItem("warning", "low_flow", "Low flow", "2026-12-07T10:00:00Z"),
  ];

  it("lists the alarms most severe first with age", () => {
    const hass = makeHass({ states: { active_alarms: ["3", { alarms }] } });
    const card = mount({}, hass);
    const items = qa(card, ".alarm");
    expect(items.map((item) => item.dataset.severity)).toEqual(["critical", "warning", "info"]);
    expect(textOf(items[0])).toContain("Pump error");
    expect(textOf(items[0])).toContain("since 2 hours ago");
    expect(textOf(items[1])).toContain("since 2 days ago");
    expect(textOf(items[2])).toContain("since now");
    expect(items[0].getAttribute("aria-label")).toBe("Critical: Pump error, since 2 hours ago");
    expect(items[0].dataset.entity).toBe(idOf(hass, "active_alarms"));
  });

  it("falls back to the alarm sensor attribute and to the message for unknown codes", () => {
    const list = [alarmItem("warning", "something_new", "Something new happened")];
    const card = mount(
      {},
      makeHass({
        states: {
          alarm: ["off", { alarms: list }],
          active_alarms: ["unavailable", {}],
        },
      }),
    );
    expect(textOf(q(card, ".alarm-title"))).toBe("Something new happened");
    card.hass = makeHass({
      states: { alarm: ["on", { alarms: list }], active_alarms: ["unavailable", {}] },
    });
    expect(textOf(q(card, ".banner-title"))).toBe("Something new happened");
  });

  it("caps the list", () => {
    const many = Array.from({ length: 8 }, (_, index) =>
      alarmItem("info", `code${index}`, `Alarm ${index}`),
    );
    const card = mount({}, makeHass({ states: { active_alarms: ["8", { alarms: many }] } }));
    expect(qa(card, ".alarm")).toHaveLength(5);
    expect(textOf(q(card, ".alarm-more"))).toBe("and 3 more");
  });

  it("is hidden when empty, missing or switched off", () => {
    expect(visible(q(mount({}, makeHass()), ".alarms"))).toBe(false);
    const hass = makeHass({ states: { active_alarms: ["1", { alarms }] } });
    expect(visible(q(mount({ show_alarms: false }, hass), ".alarms"))).toBe(false);
    expect(visible(q(mount({}, makeHass({ omit: ["alarm", "active_alarms"] })), ".alarms"))).toBe(
      false,
    );
  });

  it("ignores malformed alarm attributes", () => {
    const card = mount(
      {},
      makeHass({
        states: { active_alarms: ["1", { alarms: [null, "x", { severity: "weird" }] }] },
      }),
    );
    expect(qa(card, ".alarm")).toHaveLength(1);
    expect(qa(card, ".alarm")[0].dataset.severity).toBe("info");
  });
});

describe("more info", () => {
  it("fires hass-more-info with the entity id, bubbling out of the shadow root", () => {
    const hass = makeHass();
    const card = mount({}, hass);
    const seen = [];
    document.body.addEventListener("hass-more-info", (event) => seen.push(event.detail.entityId));
    q(card, ".hero").click();
    q(card, ".row-value").click();
    q(card, ".info").click();
    q(card, ".subtitle").click();
    q(card, ".row-sub").click();
    q(card, ".pill").click();
    expect(seen).toEqual(
      [
        "room_temperature",
        "water_setpoint",
        "decision_reason",
        "control_mode",
        "pump_water_target",
        "connectivity",
      ].map((key) => idOf(hass, key)),
    );
  });

  it("does not fire for a control", () => {
    const card = mount({}, makeHass());
    const spy = vi.fn();
    document.body.addEventListener("hass-more-info", spy);
    q(card, '[data-action="boost"]').click();
    expect(spy).not.toHaveBeenCalled();
  });
});

describe("languages", () => {
  const dutch = (states = {}) =>
    makeHass({
      states,
      hass: {
        language: "nl",
        locale: {
          language: "nl",
          number_format: "language",
          time_format: "24",
          time_zone: "local",
        },
      },
    });

  it("shows Dutch texts and Dutch number format", () => {
    const card = mount(
      { show_controls: true },
      dutch({
        control_mode: ["shadow", {}],
        publishing: ["off", {}],
        boost: ["on", {}],
        boost_end: ["2026-12-09T13:20:00Z", {}],
        room_temperature: ["20.8", { unit_of_measurement: "°C" }],
      }),
    );
    expect(textOf(q(card, ".hero-value"))).toBe("20,8 °C");
    expect(textOf(q(card, ".hero-target"))).toBe("Streef 21,0 °C");
    expect(textOf(q(card, ".pill"))).toBe("Alles in orde");
    expect(textOf(q(card, ".subtitle"))).toBe("Meekijken");
    expect(textOf(q(card, "#tip-reason"))).toBe("Volgt de buitentemperatuur");
    expect(textOf(qa(card, ".tag")[0])).toContain("Boost tot 13:20");
    expect(textOf(qa(card, ".tag")[0])).toContain("nog 1 uur 20 min");
    expect(q(card, '[data-action="pause"]').getAttribute("aria-label")).toBe("Pauzeren");
  });

  it("shows Dutch alarm titles, dates and relative times", () => {
    const list = [
      alarmItem("warning", "low_flow", "Low flow", "2026-12-09T09:00:00Z"),
      alarmItem("info", "stove_mode", "Stove", "2026-12-09T09:00:00Z"),
    ];
    const card = mount(
      {},
      dutch({
        alarm: ["on", { critical: false, alarms: [list[0]] }],
        active_alarms: ["2", { alarms: list }],
        away: ["on", {}],
        away_end: ["2026-12-12T18:00:00Z", {}],
      }),
    );
    expect(textOf(q(card, ".banner-title"))).toBe("Laag debiet");
    expect(textOf(q(card, ".banner-message"))).toBe("");
    expect(textOf(q(card, ".alarms-title"))).toBe("Ook actief");
    expect(textOf(q(card, ".alarm"))).toContain("Houtkachelmodus");
    expect(textOf(q(card, ".alarm"))).toContain("sinds 3 uur geleden");
    expect(textOf(qa(card, ".tag")[1])).toMatch(/Afwezig tot za 12 dec\.? om 18:00/);
  });

  it("shows Dutch unreachable texts", () => {
    const card = mount(
      {},
      dutch({ connectivity: ["off", { unreachable_since: "2026-12-09T11:20:00Z" }] }),
    );
    expect(textOf(q(card, ".pill"))).toBe("Niet bereikbaar");
    expect(textOf(q(card, ".banner-message"))).toBe(
      "Geen contact sinds 11:20 (40 minuten geleden).",
    );
  });

  it("takes the language from hass.language when the locale has none", () => {
    const card = mount({}, makeHass({ hass: { language: "nl-NL", locale: undefined } }));
    expect(textOf(q(card, ".pill"))).toBe("Alles in orde");
  });

  it("falls back to English for other languages", () => {
    const card = mount({}, makeHass({ hass: { language: "de", locale: { language: "de" } } }));
    expect(textOf(q(card, ".pill"))).toBe("All fine");
    expect(mod.pickLanguage(undefined)).toBe("en");
  });

  it("has the same keys in both languages", () => {
    const keys = (value) =>
      Object.entries(value).flatMap(([key, inner]) =>
        typeof inner === "object" ? keys(inner).map((sub) => `${key}.${sub}`) : [key],
      );
    expect(keys(mod.STRINGS.nl).sort()).toEqual(keys(mod.STRINGS.en).sort());
  });

  it("honours the number format setting", () => {
    const build = (format) =>
      textOf(
        q(
          mount(
            {},
            makeHass({
              states: { room_temperature: ["1234.5", { unit_of_measurement: "W" }] },
              hass: { locale: { language: "en", number_format: format, time_zone: "local" } },
            }),
          ),
          ".hero-value",
        ),
      );
    expect(build("decimal_comma")).toBe("1.234,5 W");
    expect(build("comma_decimal")).toBe("1,234.5 W");
    expect(build("none")).toBe("1234.5 W");
    expect(build("system")).toMatch(/1.?234.5/);
  });
});

describe("rendering", () => {
  it("renders only when a relevant entity, the locale or the config changed", () => {
    const hass = makeHass();
    const card = mount({}, hass);
    const hero = q(card, ".hero-value");
    const spy = vi.spyOn(mod.OvenbirdCard.prototype, "_patch");
    card.hass = { ...hass };
    card.hass = {
      ...hass,
      states: { ...hass.states, "sensor.unrelated": { state: "1", attributes: {} } },
    };
    expect(spy).not.toHaveBeenCalled();
    card.hass = withState(hass, "room_temperature", "22.0");
    expect(spy).toHaveBeenCalledTimes(1);
    card.hass = { ...card.hass, locale: { ...card.hass.locale } };
    expect(spy).toHaveBeenCalledTimes(2);
    card.setConfig({ compact: true });
    expect(spy).toHaveBeenCalledTimes(3);
    expect(q(card, ".hero-value")).toBe(hero);
    spy.mockRestore();
  });

  it("keeps the same DOM nodes across updates so focus survives", () => {
    const hass = makeHass();
    const card = mount({ show_controls: true }, hass);
    const boost = q(card, '[data-action="boost"]');
    boost.focus();
    card.hass = withState(hass, "room_temperature", "19.9");
    card.hass = withState(card.hass, "boost", "on");
    expect(q(card, '[data-action="boost"]')).toBe(boost);
    expect(card.shadowRoot.activeElement).toBe(boost);
  });

  it("marks compact mode", () => {
    const card = mount({ compact: true }, makeHass());
    expect(q(card, ".card").dataset.compact).toBe("");
    expect(card.getGridOptions().min_columns).toBe(4);
    card.setConfig({});
    expect(q(card, ".card").dataset.compact).toBeUndefined();
  });

  it("estimates a card size that grows with content", () => {
    const quiet = mount({}, makeHass()).getCardSize();
    const alarms = [alarmItem("warning", "low_flow", "x"), alarmItem("info", "stove_mode", "y")];
    const busy = mount(
      {},
      makeHass({
        states: {
          boost: ["on", {}],
          boost_end: ["2026-12-09T13:00:00Z", {}],
          alarm: ["on", { alarms }],
          active_alarms: ["2", { alarms }],
        },
      }),
    ).getCardSize();
    expect(busy).toBeGreaterThan(quiet);
    expect(mount({ compact: true }, makeHass()).getCardSize()).toBeLessThan(quiet);
    expect(document.createElement("ovenbird-card").getCardSize()).toBe(3);
  });

  it("stops its timer when removed", () => {
    const card = mount({}, makeHass());
    const spy = vi.spyOn(card, "_render");
    card.remove();
    vi.advanceTimersByTime(120000);
    expect(spy).not.toHaveBeenCalled();
  });

  it("exposes the hass it was given", () => {
    const hass = makeHass();
    expect(mount({}, hass).hass).toBe(hass);
  });
});
