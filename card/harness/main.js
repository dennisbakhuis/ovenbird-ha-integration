import "../../custom_components/ovenbird/frontend/ovenbird-card.js";
import { scenarios } from "./scenarios.js";

const params = new URLSearchParams(location.search);
const width = Number(params.get("width") || 300);
const only = params.get("scenario");
document.documentElement.dataset.theme = params.get("theme") === "dark" ? "dark" : "light";

const stage = document.getElementById("stage");
for (const scenario of scenarios) {
  if (only && only !== scenario.id) continue;
  const cell = document.createElement("div");
  cell.className = "cell";
  cell.style.width = `${width}px`;
  cell.dataset.scenario = scenario.id;
  const card = document.createElement("ovenbird-card");
  card.setConfig(scenario.config);
  card.hass = scenario.hass;
  card.id = `card-${scenario.id}`;
  cell.append(card);
  stage.append(cell);
  if (scenario.open === "pause") card.shadowRoot.querySelector('[data-action="pause"]').click();
}
document.body.dataset.ready = "1";
