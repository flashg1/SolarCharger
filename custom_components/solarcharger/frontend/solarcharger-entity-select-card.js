/**
 * Custom Lovelace card: a select entity whose options are entity IDs, shown
 * as a text box that filters its choices as you type (a native <input> with
 * a <datalist>), instead of HA's more-info dropdown, which cannot be searched.
 *
 * The select entity stays the source of truth: choices come from its
 * `options` attribute and a pick calls select.select_option. Uses no HA
 * frontend internals, so frontend releases cannot break it.
 *
 * Only an exact option commits; anything else reverts to the current value.
 * An empty box also reverts, so clearing to retype and clicking away is not a
 * silent "None" -- picking the "None" option is the explicit way to clear it.
 */

const NONE_OPTION = "None";
const NONE_LABEL = "Clear selection";
const NO_SELECTION_STATES = ["unknown", "unavailable", NONE_OPTION];

class SolarchargerEntitySelectCard extends HTMLElement {
  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("solarcharger-entity-select-card: entity is required");
    }
    this._config = config;
    this._optionsKey = null; // force a datalist rebuild
    this._build();
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  get hass() {
    return this._hass;
  }

  getCardSize() {
    return 1;
  }

  _build() {
    if (this.shadowRoot) return;

    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `
      <style>
        ha-card {
          height: 100%;
          box-sizing: border-box;
          padding: 8px 12px;
          display: flex;
          flex-direction: column;
          justify-content: center;
          gap: 4px;
        }
        .name {
          font-weight: 500;
          font-size: 14px;
          color: var(--primary-text-color);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          cursor: pointer;
        }
        input {
          width: 100%;
          box-sizing: border-box;
          padding: 4px 6px;
          font: inherit;
          font-size: 13px;
          color: var(--primary-text-color);
          background: var(--card-background-color);
          border: 1px solid var(--divider-color);
          border-radius: var(--ha-border-radius-sm, 4px);
        }
        input:focus {
          outline: none;
          border-color: var(--primary-color);
        }
        input[aria-invalid="true"] {
          border-color: var(--error-color);
        }
      </style>
      <ha-card>
        <div class="name"></div>
        <input type="text" list="choices" autocomplete="off" spellcheck="false" />
        <datalist id="choices"></datalist>
      </ha-card>
    `;

    this._input = this.shadowRoot.querySelector("input");

    this.shadowRoot.querySelector(".name").addEventListener("click", () =>
      this.dispatchEvent(
        new CustomEvent("hass-more-info", {
          detail: { entityId: this._config.entity },
          bubbles: true,
          composed: true,
        })
      )
    );
    // Picking from the datalist fires "input" without a typing inputType, and
    // should commit immediately; typed text only commits on Enter or blur.
    this._input.addEventListener("input", (ev) => {
      this._input.removeAttribute("aria-invalid");
      if (ev.inputType === undefined || ev.inputType === "insertReplacementText") {
        this._commit();
      }
    });
    this._input.addEventListener("change", () => this._commit());
    this._input.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") {
        this._revert();
        this._input.blur();
      }
    });
  }

  _stateObj() {
    return this._hass && this._config ? this._hass.states[this._config.entity] : undefined;
  }

  /** The select's options: entity IDs, plus "None" to clear the selection. */
  _options(stateObj) {
    return (stateObj && stateObj.attributes.options) || [];
  }

  /** The selected entity ID, or "" when nothing is selected. */
  _currentValue(stateObj) {
    if (!stateObj || NO_SELECTION_STATES.includes(stateObj.state)) return "";
    return stateObj.state;
  }

  _render() {
    if (!this._hass || !this._config || !this.shadowRoot) return;

    const stateObj = this._stateObj();
    const name = this.shadowRoot.querySelector(".name");
    name.textContent =
      this._config.name || (stateObj && stateObj.attributes.friendly_name) || this._config.entity;

    const options = this._options(stateObj);
    const optionsKey = options.join("\n");
    if (optionsKey !== this._optionsKey) {
      const datalist = this.shadowRoot.querySelector("datalist");
      datalist.replaceChildren(
        ...options.map((value) => {
          const option = document.createElement("option");
          option.value = value;
          const label =
            value === NONE_OPTION ? NONE_LABEL : this._hass.states[value]?.attributes.friendly_name;
          if (label) option.label = label;
          return option;
        })
      );
      this._optionsKey = optionsKey;
    }

    const unavailable = !stateObj || stateObj.state === "unavailable";
    const current = this._currentValue(stateObj);
    this._input.disabled = unavailable;
    this._input.placeholder = unavailable ? "Unavailable" : "Type to search";
    this._input.title = current;

    // Don't overwrite what the user is typing when an unrelated state update arrives.
    if (this.shadowRoot.activeElement !== this._input) {
      this._input.value = current;
    }
  }

  _revert() {
    this._input.removeAttribute("aria-invalid");
    this._input.value = this._currentValue(this._stateObj());
  }

  _commit() {
    const stateObj = this._stateObj();
    const value = this._input.value.trim();
    // A datalist pick commits on "input", then blurring fires "change" with the same value.
    if (value === this._pendingOption) return;
    // "None" is shown as an empty box, so picking it while already empty changes nothing.
    const normalized = value === NONE_OPTION ? "" : value;
    if (value === "" || normalized === this._currentValue(stateObj)) {
      this._revert();
      return;
    }
    if (!this._options(stateObj).includes(value)) {
      this._input.setAttribute("aria-invalid", "true");
      this._input.value = this._currentValue(stateObj);
      return;
    }
    this._selectOption(value);
  }

  async _selectOption(option) {
    this._pendingOption = option;
    try {
      await this._hass.callService("select", "select_option", {
        entity_id: this._config.entity,
        option,
      });
      if (this.shadowRoot.activeElement === this._input) {
        this._input.blur();
      }
    } catch (err) {
      console.error("solarcharger-entity-select-card: select_option failed", err);
      this._revert();
    } finally {
      this._pendingOption = null;
    }
  }
}

customElements.define("solarcharger-entity-select-card", SolarchargerEntitySelectCard);
