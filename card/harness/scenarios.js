import { makeHass } from "../test/helpers.js";

const dutch = {
  language: "nl",
  locale: { language: "nl", number_format: "language", time_format: "24", time_zone: "local" },
};
const alarm = (severity, code, message, since) => ({ code, severity, message, since });

const warning = alarm(
  "warning",
  "low_flow",
  "Water flow is below the minimum",
  "2026-12-09T10:30:00Z",
);
const critical = alarm(
  "critical",
  "pump_error",
  "The heat pump reports error H99",
  "2026-12-09T11:40:00Z",
);
const info = alarm("info", "stove_mode", "Wood stove mode started", "2026-12-09T11:00:00Z");

const withDevice = (hass) => {
  hass.devices = { dev1: { id: "dev1", configuration_url: "http://ovenbird.local:8080" } };
  return hass;
};

const raw = [
  { id: "fine-auto", title: "All fine, automatic", config: {}, hass: makeHass() },
  {
    id: "shadow-not-sending",
    title: "Shadow, not sending",
    config: {},
    hass: makeHass({
      states: {
        control_mode: ["shadow", {}],
        publishing: ["off", { refusals: [] }],
        decision_reason: [
          "room_feedback",
          { note: "The room is 0.4 K below the target, so the setpoint goes up by 1 K." },
        ],
      },
    }),
  },
  {
    id: "auto-not-sending",
    title: "Automatic but not sending",
    config: {},
    hass: makeHass({ states: { publishing: ["off", { refusals: [] }] } }),
  },
  {
    id: "boost",
    title: "Boost active",
    config: {},
    hass: makeHass({
      states: {
        boost: ["on", {}],
        boost_end: ["2026-12-09T13:20:00Z", { remaining_s: 4800 }],
        decision_reason: ["room_target", {}],
        water_setpoint: ["42.0", { unit_of_measurement: "°C" }],
        room_target: ["22", { unit_of_measurement: "°C" }],
      },
    }),
  },
  {
    id: "away",
    title: "Away",
    config: {},
    hass: makeHass({
      states: {
        away: ["on", { phase: "away" }],
        away_end: ["2026-12-12T18:00:00Z", {}],
        decision_reason: ["away", {}],
        room_target: ["16", { unit_of_measurement: "°C" }],
        room_temperature: ["17.2", { unit_of_measurement: "°C" }],
        water_setpoint: ["25.0", { unit_of_measurement: "°C" }],
      },
    }),
  },
  {
    id: "wood-stove",
    title: "Wood stove",
    config: {},
    hass: makeHass({
      states: {
        wood_stove: ["on", { source: "manual" }],
        decision_reason: ["stove", {}],
        room_temperature: ["22.6", { unit_of_measurement: "°C" }],
      },
    }),
  },
  {
    id: "alarm-warning",
    title: "Alarm, warning",
    config: {},
    hass: makeHass({
      states: {
        alarm: ["on", { critical: false, alarms: [warning] }],
        active_alarms: ["2", { alarms: [warning, info] }],
      },
    }),
  },
  {
    id: "critical-health",
    title: "Critical alarm and health problem",
    config: {},
    hass: makeHass({
      states: {
        alarm: ["on", { critical: true, alarms: [critical, warning] }],
        active_alarms: ["3", { alarms: [warning, critical, info] }],
        health_problem: ["on", { reason: "heishamon: dead" }],
        publishing: ["off", {}],
      },
    }),
  },
  {
    id: "unreachable",
    title: "Unreachable",
    config: {},
    hass: makeHass({
      states: {
        connectivity: [
          "off",
          {
            unreachable_since: "2026-12-09T09:10:00Z",
            problem: "Connection timed out",
          },
        ],
        health_problem: ["unavailable", {}],
        alarm: ["unavailable", {}],
        publishing: ["unavailable", {}],
        control_mode: ["unavailable", {}],
        water_setpoint: ["unavailable", {}],
        pump_water_target: ["unavailable", {}],
        room_temperature: ["unavailable", {}],
        room_target: ["unavailable", {}],
        outside_temperature: ["unavailable", {}],
        decision_reason: ["unavailable", {}],
        active_alarms: ["unavailable", {}],
        boost: ["unavailable", {}],
        wood_stove: ["unavailable", {}],
        control: ["unavailable", {}],
      },
    }),
  },
  { id: "compact", title: "Compact", config: { compact: true }, hass: makeHass() },
  {
    id: "controls-on",
    title: "Controls on",
    config: { show_controls: true },
    hass: makeHass({ states: { boost: ["on", {}], boost_end: ["2026-12-09T13:20:00Z", {}] } }),
  },
  {
    id: "paused-link",
    title: "Paused, link only",
    config: {},
    hass: makeHass({ states: { control_mode: ["paused", {}], publishing: ["off", {}] } }),
  },
  {
    id: "dutch",
    title: "Dutch with boost and alarm",
    config: { name: "Verwarming" },
    hass: makeHass({
      hass: dutch,
      states: {
        boost: ["on", {}],
        boost_end: ["2026-12-09T13:20:00Z", {}],
        alarm: ["on", { critical: false, alarms: [warning] }],
        active_alarms: ["1", { alarms: [warning] }],
        control_mode: ["shadow", {}],
        publishing: ["off", {}],
      },
    }),
  },
  {
    id: "missing-optional",
    title: "Missing optional entities",
    config: {},
    hass: makeHass({
      omit: [
        "pump_water_target",
        "outside_temperature",
        "room_target",
        "decision_reason",
        "wood_stove",
        "active_alarms",
        "boost_end",
        "away_end",
      ],
    }),
  },
  {
    id: "pause-confirm",
    title: "Pause confirmation open",
    config: { show_controls: true },
    hass: makeHass(),
    open: "pause",
  },
];

export const scenarios = raw.map((scenario) => ({ ...scenario, hass: withDevice(scenario.hass) }));
