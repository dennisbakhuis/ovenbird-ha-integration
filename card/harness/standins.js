import * as mdi from "/node_modules/@mdi/js/mdi.js";

class HaCard extends HTMLElement {
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>
      :host { display: block; background: var(--card-background-color); border-radius: 12px;
        border: 1px solid var(--divider-color); box-shadow: 0 1px 2px rgba(0,0,0,.08); color: var(--primary-text-color); overflow: hidden; }
    </style><slot></slot>`;
  }
}

class HaIcon extends HTMLElement {
  static get observedAttributes() {
    return ["icon"];
  }
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>
      :host { display: inline-flex; width: var(--mdc-icon-size, 24px); height: var(--mdc-icon-size, 24px); align-items: center; justify-content: center; flex: none; }
      svg { width: 100%; height: 100%; fill: currentColor; display: block; }
    </style><svg viewBox="0 0 24 24" aria-hidden="true"><path d=""></path></svg>`;
  }
  attributeChangedCallback() {
    const name = (this.getAttribute("icon") || "").replace(/^mdi:/, "");
    const key = "mdi" + name.replace(/(^|-)(\w)/g, (_, __, letter) => letter.toUpperCase());
    this.shadowRoot.querySelector("path").setAttribute("d", mdi[key] || "");
    if (!mdi[key]) console.error("harness: unknown icon " + name);
  }
}

customElements.define("ha-card", HaCard);
customElements.define("ha-icon", HaIcon);
