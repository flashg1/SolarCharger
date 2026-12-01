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
 * silent "None" -- the clear button is the explicit way to select "None".
 */

const NONE_OPTION = "None";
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
        .header {
          display: flex;
          align-items: center;
          gap: 4px;
        }
        .name {
          flex: 1;
          min-width: 0;
          font-weight: 500;
          font-size: 14px;
          color: var(--primary-text-color);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          cursor: text;
        }
        button.info {
          display: flex;
          padding: 2px;
        }
        button.info svg {
          width: 18px;
          height: 18px;
          fill: currentColor;
        }
        button.info:hover {
          color: var(--primary-color);
        }
        .field {
          display: flex;
          align-items: center;
          gap: 4px;
        }
        input {
          flex: 1;
          min-width: 0;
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
        button {
          flex: none;
          border: none;
          background: none;
          padding: 2px 6px;
          font-size: 16px;
          line-height: 1;
          color: var(--secondary-text-color);
          cursor: pointer;
        }
        button:disabled {
          visibility: hidden;
        }
      </style>
      <ha-card>
        <div class="header">
          <label class="name" for="search"></label>
          <button type="button" class="info" aria-label="More info" title="More info">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M11,9H13V7H11M12,20C7.59,20 4,16.41 4,12C4,7.59 7.59,4 12,4C16.41,4 20,7.59 20,12C20,16.41 16.41,20 12,20M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2M11,17H13V11H11V17Z" />
            </svg>
          </button>
        </div>
        <div class="field">
          <input id="search" type="text" list="choices" autocomplete="off" spellcheck="false" />
          <button type="button" class="clear" aria-label="Clear" title="Clear">&times;</button>
        </div>
        <datalist id="choices"></datalist>
      </ha-card>
    `;

    this._input = this.shadowRoot.querySelector("input");
    this._clearButton = this.shadowRoot.querySelector("button.clear");

    // The name is a <label> for the input, so clicking it focuses the search box.
    this.shadowRoot.querySelector("button.info").addEventListener("click", () =>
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
    this._clearButton.addEventListener("click", () => this._selectOption(NONE_OPTION));
  }

  _stateObj() {
    return this._hass && this._config ? this._hass.states[this._config.entity] : undefined;
  }

  /** The select's entity choices, without its "None" option. */
  _choices(stateObj) {
    const options = (stateObj && stateObj.attributes.options) || [];
    return options.filter((option) => option !== NONE_OPTION);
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

    const choices = this._choices(stateObj);
    const optionsKey = choices.join("\n");
    if (optionsKey !== this._optionsKey) {
      const datalist = this.shadowRoot.querySelector("datalist");
      datalist.replaceChildren(
        ...choices.map((entityId) => {
          const option = document.createElement("option");
          option.value = entityId;
          const friendlyName = this._hass.states[entityId]?.attributes.friendly_name;
          if (friendlyName) option.label = friendlyName;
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
    this._clearButton.disabled =
      unavailable || current === "" || !(stateObj.attributes.options || []).includes(NONE_OPTION);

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
    if (value === "" || value === this._currentValue(stateObj)) {
      this._revert();
      return;
    }
    if (!this._choices(stateObj).includes(value)) {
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
