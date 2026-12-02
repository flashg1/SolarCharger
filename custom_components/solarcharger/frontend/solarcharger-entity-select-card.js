/**
 * Custom Lovelace card: a select entity whose options are entity IDs, shown
 * as a text box with its own searchable dropdown list, instead of HA's
 * more-info dropdown, which cannot be searched.
 *
 * The list is drawn by this card rather than a native <datalist>, because
 * Android WebView (the HA Companion app) and Firefox for Android show no
 * datalist suggestions at all, and other browsers filter, style and order
 * them differently.
 *
 * The select entity stays the source of truth: choices come from its
 * `options` attribute and a pick calls select.select_option. Uses no HA
 * frontend internals, so frontend releases cannot break it.
 *
 * Typing filters by entity ID and friendly name. Only a listed option
 * commits; leaving the box any other way reverts to the current value, so
 * picking the "None" option is the only way to clear the selection.
 */

const NONE_OPTION = "None";
const NONE_LABEL = "Clear selection";
const NO_SELECTION_STATES = ["unknown", "unavailable", NONE_OPTION];
const MAX_LIST_HEIGHT = 320;
const MIN_LIST_WIDTH = 280;
const GAP = 4;
const VIEWPORT_MARGIN = 8;
const SUPPORTS_POPOVER =
  typeof HTMLElement !== "undefined" && typeof HTMLElement.prototype.showPopover === "function";

class SolarchargerEntitySelectCard extends HTMLElement {
  constructor() {
    super();
    this._isOpen = false;
    this._filter = "";
    this._items = [];
    this._activeValue = null;
    this._listKey = null;
    this._pending = null;
    this._pointerInList = false;
    this._trackedRect = null;

    // Follow the box each frame while open: scroll events from HA's own scroll
    // containers do not reach this card, and the on-screen keyboard animates in.
    this._track = () => {
      if (!this._isOpen) return;
      const rect = this._input.getBoundingClientRect();
      const viewport = window.visualViewport;
      const key = [
        rect.top,
        rect.left,
        rect.width,
        viewport ? viewport.height : window.innerHeight,
        viewport ? viewport.offsetTop : 0,
      ].join();
      if (key !== this._trackedRect) {
        this._trackedRect = key;
        this._position();
      }
      this._trackFrame = requestAnimationFrame(this._track);
    };
    this._onOutsidePointer = (ev) => {
      if (ev.composedPath().includes(this)) return;
      this._closeList();
      if (this.shadowRoot.activeElement !== this._input) this._revert();
    };
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("solarcharger-entity-select-card: entity is required");
    }
    this._config = config;
    this._listKey = null; // force a list rebuild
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

  disconnectedCallback() {
    this._closeList();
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
        .field {
          position: relative;
        }
        input {
          width: 100%;
          box-sizing: border-box;
          padding: 4px 28px 4px 6px;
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
        .toggle {
          position: absolute;
          top: 0;
          right: 0;
          bottom: 0;
          width: 28px;
          padding: 0;
          border: none;
          background: none;
          color: var(--secondary-text-color);
          cursor: pointer;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        .toggle svg {
          width: 20px;
          height: 20px;
          fill: currentColor;
        }
        .toggle:disabled {
          visibility: hidden;
        }
        /* No "display" here: the popover's own UA rule hides it while closed. */
        .list {
          position: fixed;
          inset: auto;
          margin: 0;
          padding: 4px 0;
          box-sizing: border-box;
          overflow-y: auto;
          overscroll-behavior: contain;
          z-index: 9999;
          font-family: var(--ha-font-family-body, inherit);
          color: var(--primary-text-color);
          background: var(--card-background-color, var(--primary-background-color, #fff));
          border: 1px solid var(--divider-color);
          border-radius: var(--ha-card-border-radius, 12px);
          box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
        }
        .item {
          min-height: 40px;
          box-sizing: border-box;
          padding: 6px 12px;
          display: flex;
          flex-direction: column;
          justify-content: center;
          cursor: pointer;
        }
        .item.active {
          background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.15);
        }
        @media (hover: hover) {
          .item:hover {
            background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.15);
          }
        }
        .primary {
          font-size: 14px;
          word-break: break-all;
        }
        .item.selected .primary {
          color: var(--primary-color);
        }
        .secondary {
          font-size: 12px;
          color: var(--secondary-text-color);
        }
        .empty {
          padding: 8px 12px;
          font-size: 13px;
          color: var(--secondary-text-color);
        }
      </style>
      <ha-card>
        <div class="name"></div>
        <div class="field">
          <input
            type="text"
            role="combobox"
            aria-autocomplete="list"
            aria-expanded="false"
            aria-controls="list"
            autocomplete="off"
            spellcheck="false"
          />
          <button type="button" class="toggle" tabindex="-1" aria-label="Show options">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7,10L12,15L17,10H7Z" /></svg>
          </button>
        </div>
        <div class="list" id="list" role="listbox" popover="manual"></div>
      </ha-card>
    `;

    this._input = this.shadowRoot.querySelector("input");
    this._toggle = this.shadowRoot.querySelector(".toggle");
    this._list = this.shadowRoot.querySelector(".list");
    if (!SUPPORTS_POPOVER) this._list.hidden = true;

    this.shadowRoot.querySelector(".name").addEventListener("click", () =>
      this.dispatchEvent(
        new CustomEvent("hass-more-info", {
          detail: { entityId: this._config.entity },
          bubbles: true,
          composed: true,
        })
      )
    );

    // Empty the box on focus, showing the current value as the placeholder, so typing
    // replaces it. Selecting the text instead pops up Android's copy/paste menu.
    this._input.addEventListener("focus", () => {
      this._focused = true;
      this._input.value = "";
      this._updatePlaceholder();
      this._filter = "";
      this._activeValue = null;
      this._listKey = null;
      this._openList();
    });
    this._input.addEventListener("blur", () => {
      this._focused = false;
      // Some touch browsers move focus before the tap's click; let the click pick the entry.
      if (this._pointerInList) return;
      this._closeList();
      this._revert();
    });
    this._input.addEventListener("input", () => {
      this._input.removeAttribute("aria-invalid");
      this._filter = this._input.value;
      this._activeValue = null;
      this._listKey = null;
      this._openList();
    });
    this._input.addEventListener("keydown", (ev) => this._onKeydown(ev));

    // Keep focus in the input (and the keyboard up) when tapping the arrow or an entry.
    this._toggle.addEventListener("mousedown", (ev) => ev.preventDefault());
    this._list.addEventListener("mousedown", (ev) => ev.preventDefault());
    this._list.addEventListener("pointerdown", () => {
      this._pointerInList = true;
    });
    const releasePointer = () => {
      // After the click that follows pointerup has been handled.
      setTimeout(() => {
        this._pointerInList = false;
      }, 0);
    };
    this._list.addEventListener("pointerup", releasePointer);
    this._list.addEventListener("pointercancel", releasePointer);

    // The arrow opens the full list without focusing the input, so a phone shows no keyboard.
    this._toggle.addEventListener("click", () => {
      if (this._isOpen) {
        this._closeList();
        return;
      }
      this._filter = "";
      this._activeValue = null;
      this._listKey = null;
      this._openList();
    });
    this._list.addEventListener("click", (ev) => {
      const item = ev.target.closest(".item");
      if (item) this._choose(item.dataset.value);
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

  /** What the box shows: a just-picked value until the state catches up, else the current one. */
  _displayValue(stateObj) {
    return this._pending !== null ? this._pending : this._currentValue(stateObj);
  }

  _label(value) {
    if (value === NONE_OPTION) return NONE_LABEL;
    return this._hass.states[value]?.attributes.friendly_name || "";
  }

  _render() {
    if (!this._hass || !this._config || !this.shadowRoot) return;

    const stateObj = this._stateObj();
    this.shadowRoot.querySelector(".name").textContent =
      this._config.name || (stateObj && stateObj.attributes.friendly_name) || this._config.entity;

    const unavailable = !stateObj || stateObj.state === "unavailable";
    this._input.disabled = unavailable;
    this._toggle.disabled = unavailable;
    this._updatePlaceholder();
    this._input.title = this._currentValue(stateObj);
    if (unavailable) this._closeList();

    // Don't overwrite what the user is typing when an unrelated state update arrives.
    if (this.shadowRoot.activeElement !== this._input) {
      this._input.value = this._displayValue(stateObj);
    }
    // HA sends updates constantly; _renderList only rebuilds an open list if its
    // contents changed, otherwise its scroll position would jump back to the top.
    if (this._isOpen) this._renderList();
  }

  _renderList() {
    const stateObj = this._stateObj();
    const current = this._currentValue(stateObj);
    const selectedValue = current === "" ? NONE_OPTION : current;
    const tokens = this._filter.trim().toLowerCase().split(/\s+/).filter(Boolean);

    const items = this._options(stateObj)
      .map((value) => ({ value, label: this._label(value) }))
      .filter((item) => {
        const text = `${item.value} ${item.label}`.toLowerCase();
        return tokens.every((token) => text.includes(token));
      });

    const listKey = [this._filter, selectedValue, ...items.map((i) => `${i.value}|${i.label}`)].join("\n");
    if (listKey === this._listKey) return;
    this._listKey = listKey;
    this._items = items;

    if (!items.some((item) => item.value === this._activeValue)) {
      // While typing, highlight the best match so Enter picks it; otherwise the current one.
      if (tokens.length) {
        this._activeValue = items.length ? items[0].value : null;
      } else {
        this._activeValue = items.some((item) => item.value === selectedValue) ? selectedValue : null;
      }
    }

    if (!items.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "No matching entities";
      this._list.replaceChildren(empty);
    } else {
      this._list.replaceChildren(
        ...items.map((item, index) => {
          const el = document.createElement("div");
          el.className = "item";
          el.id = `option-${index}`;
          el.setAttribute("role", "option");
          el.dataset.value = item.value;
          const selected = item.value === selectedValue;
          el.classList.toggle("selected", selected);
          el.setAttribute("aria-selected", String(selected));

          const primary = document.createElement("div");
          primary.className = "primary";
          primary.textContent = item.value;
          el.appendChild(primary);
          if (item.label) {
            const secondary = document.createElement("div");
            secondary.className = "secondary";
            secondary.textContent = item.label;
            el.appendChild(secondary);
          }
          return el;
        })
      );
    }
    this._updateActive();
    if (this._isOpen) this._position();
  }

  _updateActive() {
    let activeEl = null;
    for (const el of this._list.querySelectorAll(".item")) {
      const active = el.dataset.value === this._activeValue;
      el.classList.toggle("active", active);
      if (active) activeEl = el;
    }
    if (activeEl) {
      this._input.setAttribute("aria-activedescendant", activeEl.id);
    } else {
      this._input.removeAttribute("aria-activedescendant");
    }
    return activeEl;
  }

  _openList() {
    if (this._input.disabled) return;
    if (!this._isOpen) {
      this._isOpen = true;
      if (SUPPORTS_POPOVER) {
        this._list.showPopover();
      } else {
        this._list.hidden = false;
      }
      this._input.setAttribute("aria-expanded", "true");
      document.addEventListener("pointerdown", this._onOutsidePointer, true);
      this._trackedRect = null;
      this._trackFrame = requestAnimationFrame(this._track);
    }
    this._renderList();
    this._position();
    this._updateActive()?.scrollIntoView({ block: "nearest" });
  }

  _closeList() {
    if (!this._isOpen) return;
    this._isOpen = false;
    if (SUPPORTS_POPOVER) {
      this._list.hidePopover();
    } else {
      this._list.hidden = true;
    }
    this._input.setAttribute("aria-expanded", "false");
    this._input.removeAttribute("aria-activedescendant");
    document.removeEventListener("pointerdown", this._onOutsidePointer, true);
    cancelAnimationFrame(this._trackFrame);
  }

  /** Place the list below the box, or above it when the on-screen keyboard leaves no room. */
  _position() {
    const rect = this._input.getBoundingClientRect();
    const viewport = window.visualViewport;
    const viewTop = viewport ? viewport.offsetTop : 0;
    const viewLeft = viewport ? viewport.offsetLeft : 0;
    const viewHeight = viewport ? viewport.height : window.innerHeight;
    const viewWidth = viewport ? viewport.width : window.innerWidth;

    const width = Math.min(Math.max(rect.width, MIN_LIST_WIDTH), viewWidth - 2 * VIEWPORT_MARGIN);
    const maxLeft = viewLeft + viewWidth - VIEWPORT_MARGIN - width;
    const left = Math.max(viewLeft + VIEWPORT_MARGIN, Math.min(rect.left, maxLeft));
    this._list.style.left = `${left}px`;
    this._list.style.width = `${width}px`;

    const spaceBelow = viewTop + viewHeight - rect.bottom - GAP - VIEWPORT_MARGIN;
    const spaceAbove = rect.top - viewTop - GAP - VIEWPORT_MARGIN;
    this._list.style.maxHeight = "none";
    const wanted = Math.min(this._list.scrollHeight, MAX_LIST_HEIGHT);
    const below = spaceBelow >= wanted || spaceBelow >= spaceAbove;
    const maxHeight = Math.max(Math.min(wanted, below ? spaceBelow : spaceAbove), 0);
    this._list.style.maxHeight = `${maxHeight}px`;
    this._list.style.top = below
      ? `${rect.bottom + GAP}px`
      : `${rect.top - GAP - this._list.offsetHeight}px`;
  }

  _moveActive(step) {
    if (!this._items.length) return;
    const index = this._items.findIndex((item) => item.value === this._activeValue);
    let next;
    if (index === -1) {
      next = step > 0 ? 0 : this._items.length - 1;
    } else {
      next = Math.min(Math.max(index + step, 0), this._items.length - 1);
    }
    this._activeValue = this._items[next].value;
    this._updateActive()?.scrollIntoView({ block: "nearest" });
  }

  _onKeydown(ev) {
    switch (ev.key) {
      case "ArrowDown":
      case "ArrowUp":
        ev.preventDefault();
        if (!this._isOpen) {
          this._openList();
        } else {
          this._moveActive(ev.key === "ArrowDown" ? 1 : -1);
        }
        break;
      case "Enter": {
        ev.preventDefault();
        const text = this._input.value.trim();
        const exact = this._options(this._stateObj()).find(
          (value) => value.toLowerCase() === text.toLowerCase()
        );
        if (this._isOpen && this._activeValue !== null) {
          this._choose(this._activeValue);
        } else if (exact !== undefined) {
          this._choose(exact);
        } else if (text !== "") {
          this._input.setAttribute("aria-invalid", "true");
        }
        break;
      }
      case "Escape":
        if (this._isOpen) {
          ev.preventDefault();
          this._closeList();
        } else {
          this._revert();
          this._input.blur();
        }
        break;
      case "Tab":
        this._closeList();
        break;
      default:
        break;
    }
  }

  _updatePlaceholder() {
    const stateObj = this._stateObj();
    if (!stateObj || stateObj.state === "unavailable") {
      this._input.placeholder = "Unavailable";
    } else {
      this._input.placeholder = (this._focused && this._displayValue(stateObj)) || "Type to search";
    }
  }

  _revert() {
    this._input.removeAttribute("aria-invalid");
    this._input.value = this._displayValue(this._stateObj());
    this._updatePlaceholder();
  }

  _choose(value) {
    this._pointerInList = false;
    this._closeList();
    this._input.removeAttribute("aria-invalid");
    const normalized = value === NONE_OPTION ? "" : value;
    if (normalized === this._currentValue(this._stateObj())) {
      this._input.blur();
      this._revert();
      return;
    }
    this._selectOption(value, normalized);
  }

  async _selectOption(option, normalized) {
    this._pending = normalized;
    this._input.value = normalized;
    this._input.blur();
    try {
      await this._hass.callService("select", "select_option", {
        entity_id: this._config.entity,
        option,
      });
    } catch (err) {
      console.error("solarcharger-entity-select-card: select_option failed", err);
    } finally {
      this._pending = null;
      this._render();
    }
  }
}

customElements.define("solarcharger-entity-select-card", SolarchargerEntitySelectCard);
