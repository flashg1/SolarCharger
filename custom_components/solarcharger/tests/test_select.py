"""Unit tests for the select platform (select.py).

The option builders only read self.hass.states and the entity registry's
.entities mapping, so the tests pass a small owner object carrying a fake hass
and monkeypatch er.async_get() to return a fake registry, rather than standing
up a real HomeAssistant instance and registering entities through it.
"""

from collections.abc import Callable
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from custom_components.solarcharger.const import (
    DOMAIN_SC,
    SELECT_DEVICE_PRESENCE_SENSOR,
    SELECT_NONE,
    START_STATE_LIST,
    SUBENTRY_CHARGER_DEVICE_DOMAIN,
)
from custom_components.solarcharger.entity import SolarChargerEntityType
import custom_components.solarcharger.select as select_module
from custom_components.solarcharger.select import (
    SolarChargerSelectEntity,
    option_presence_sensor,
    option_start_state,
    option_template_binary_sensor,
    option_template_sensor,
    option_weather_provider,
)
import pytest

from homeassistant.components.select import SelectEntityDescription

from .conftest import make_subentry

DEFAULT_OPTION = "binary_sensor.default"


# ----------------------------------------------------------------------------
def make_registry_entry(
    entity_id: str,
    *,
    device_class: str | None = None,
    original_device_class: str | None = None,
    disabled_by: str | None = None,
    platform: str = "template",
    unit_of_measurement: str | None = None,
) -> SimpleNamespace:
    """Minimal stand-in for er.RegistryEntry: only the fields the builders read."""
    return SimpleNamespace(
        entity_id=entity_id,
        domain=entity_id.split(".", 1)[0],
        device_class=device_class,
        original_device_class=original_device_class,
        disabled_by=disabled_by,
        platform=platform,
        unit_of_measurement=unit_of_measurement,
    )


def make_state(entity_id: str, **attributes: object) -> SimpleNamespace:
    """Minimal stand-in for a HA State."""
    return SimpleNamespace(entity_id=entity_id, state="on", attributes=attributes)


def make_owner(
    monkeypatch: pytest.MonkeyPatch,
    registry_entries: list[SimpleNamespace],
    states: list[SimpleNamespace],
) -> SimpleNamespace:
    """Build the object passed as `self` to an option builder, with a faked registry."""
    registry = SimpleNamespace(
        entities={entry.entity_id: entry for entry in registry_entries}
    )
    monkeypatch.setattr(select_module.er, "async_get", lambda hass: registry)

    states_by_id = {state.entity_id: state for state in states}
    hass = SimpleNamespace(
        states=SimpleNamespace(
            get=states_by_id.get,
            async_entity_ids=lambda domain: [
                entity_id
                for entity_id in states_by_id
                if entity_id.startswith(f"{domain}.")
            ],
        )
    )
    return SimpleNamespace(hass=hass)


def make_select_entity(*, is_restore_state: bool = True) -> SolarChargerSelectEntity:
    """Build a real select entity with a recording option builder."""
    entity = SolarChargerSelectEntity(
        SELECT_DEVICE_PRESENCE_SENSOR,
        make_subentry("car", data={SUBENTRY_CHARGER_DEVICE_DOMAIN: DOMAIN_SC}),
        SolarChargerEntityType.TYPE_LOCAL_ONLY,
        SelectEntityDescription(key=SELECT_DEVICE_PRESENCE_SENSOR),
        Mock(return_value=[SELECT_NONE, "binary_sensor.car_present"]),
        DEFAULT_OPTION,
        is_restore_state,
    )
    entity.update_ha_state = Mock()
    return entity


# ----------------------------------------------------------------------------
# option_presence_sensor()
# ----------------------------------------------------------------------------
def test_presence_sensor_options(monkeypatch: pytest.MonkeyPatch) -> None:
    """Enabled presence-like binary sensors and device trackers are offered, sorted."""
    owner = make_owner(
        monkeypatch,
        registry_entries=[
            make_registry_entry(
                "binary_sensor.connectivity", original_device_class="connectivity"
            ),
            make_registry_entry("binary_sensor.plug", original_device_class="plug"),
            # A user override in the registry takes precedence over the original.
            make_registry_entry(
                "binary_sensor.overridden",
                device_class="presence",
                original_device_class="motion",
            ),
            make_registry_entry("binary_sensor.state_class_only"),
            make_registry_entry("binary_sensor.motion", original_device_class="motion"),
            make_registry_entry("binary_sensor.no_class"),
            make_registry_entry("device_tracker.car"),
            make_registry_entry("sensor.presence", original_device_class="presence"),
            # Disabled entities never get a state, so they cannot be used.
            make_registry_entry(
                "binary_sensor.disabled_presence",
                original_device_class="presence",
                disabled_by="integration",
            ),
            make_registry_entry("device_tracker.disabled_car", disabled_by="user"),
        ],
        states=[
            make_state("binary_sensor.state_class_only", device_class="presence"),
            make_state("binary_sensor.motion", device_class="motion"),
            make_state("binary_sensor.no_class"),
            make_state("device_tracker.car"),
            # Legacy known_devices.yaml tracker: has a state but no registry entry.
            make_state("device_tracker.legacy_phone"),
        ],
    )

    assert option_presence_sensor(owner) == [
        SELECT_NONE,
        "binary_sensor.connectivity",
        "binary_sensor.overridden",
        "binary_sensor.plug",
        "binary_sensor.state_class_only",
        "device_tracker.car",
        "device_tracker.legacy_phone",
    ]


def test_presence_sensor_options_without_candidates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With nothing suitable, only the None option is offered."""
    owner = make_owner(monkeypatch, registry_entries=[], states=[])

    assert option_presence_sensor(owner) == [SELECT_NONE]


# ----------------------------------------------------------------------------
# option_template_binary_sensor()
# ----------------------------------------------------------------------------
def test_template_binary_sensor_options(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only enabled binary sensors without a device class are offered."""
    owner = make_owner(
        monkeypatch,
        registry_entries=[
            make_registry_entry("binary_sensor.template_b"),
            make_registry_entry("binary_sensor.template_a"),
            make_registry_entry("binary_sensor.plug", original_device_class="plug"),
            make_registry_entry("sensor.template"),
            make_registry_entry("binary_sensor.disabled_template", disabled_by="user"),
            make_registry_entry(
                "binary_sensor.disabled_plug",
                original_device_class="plug",
                disabled_by="integration",
            ),
        ],
        states=[
            make_state("binary_sensor.template_b"),
            make_state("binary_sensor.template_a"),
            make_state("binary_sensor.plug", device_class="plug"),
            make_state("sensor.template"),
        ],
    )

    assert option_template_binary_sensor(owner) == [
        SELECT_NONE,
        "binary_sensor.template_a",
        "binary_sensor.template_b",
    ]


# ----------------------------------------------------------------------------
# option_weather_provider()
# ----------------------------------------------------------------------------
def test_weather_provider_options(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every enabled weather entity is offered, regardless of state."""
    owner = make_owner(
        monkeypatch,
        registry_entries=[
            make_registry_entry("weather.home"),
            make_registry_entry("weather.bom"),
            make_registry_entry("sensor.temperature"),
            make_registry_entry("weather.disabled", disabled_by="integration"),
        ],
        states=[],
    )

    assert option_weather_provider(owner) == [
        SELECT_NONE,
        "weather.bom",
        "weather.home",
    ]


# ----------------------------------------------------------------------------
# option_template_sensor()
# ----------------------------------------------------------------------------
def test_template_sensor_options(monkeypatch: pytest.MonkeyPatch) -> None:
    """Enabled sensors, numbers and input numbers with a power unit and no device class or power class are offered."""
    owner = make_owner(
        monkeypatch,
        registry_entries=[
            make_registry_entry("sensor.net_power"),
            make_registry_entry("number.net_power"),
            make_registry_entry("input_number.net_power"),
            # Without a power unit the value cannot be trusted to be power.
            make_registry_entry("sensor.template_no_unit"),
            make_registry_entry("input_number.no_unit"),
            make_registry_entry("sensor.percentage"),
            make_registry_entry("sensor.grid_power", original_device_class="power"),
            make_registry_entry("sensor.grid_power_kw", original_device_class="power"),
            # Power with a unit that cannot be converted to W is not offered.
            make_registry_entry("sensor.grid_power_hp", original_device_class="power"),
            make_registry_entry(
                "sensor.grid_power_no_unit", original_device_class="power"
            ),
            make_registry_entry("sensor.energy", original_device_class="energy"),
            make_registry_entry("binary_sensor.template"),
            # Disabled: excluded whether or not it has a device class.
            make_registry_entry(
                "sensor.disabled_power",
                original_device_class="power",
                disabled_by="integration",
            ),
            make_registry_entry("sensor.disabled_template", disabled_by="user"),
            # Enabled but not yet loaded: the registry's class and unit are used.
            make_registry_entry(
                "sensor.unloaded_power",
                original_device_class="power",
                unit_of_measurement="W",
            ),
            make_registry_entry(
                "sensor.unloaded_power_kw",
                original_device_class="power",
                unit_of_measurement="kW",
            ),
            make_registry_entry(
                "sensor.unloaded_power_hp",
                original_device_class="power",
                unit_of_measurement="hp",
            ),
            # The live state's class and unit win over the registry entry.
            make_registry_entry("sensor.state_class_only", unit_of_measurement="hp"),
        ],
        states=[
            make_state("sensor.net_power", unit_of_measurement="W"),
            make_state("number.net_power", unit_of_measurement="kW"),
            make_state("input_number.net_power", unit_of_measurement="W"),
            make_state("sensor.template_no_unit"),
            make_state("input_number.no_unit"),
            make_state("sensor.percentage", unit_of_measurement="%"),
            make_state(
                "sensor.grid_power", device_class="power", unit_of_measurement="W"
            ),
            make_state(
                "sensor.grid_power_kw", device_class="power", unit_of_measurement="kW"
            ),
            make_state(
                "sensor.grid_power_hp", device_class="power", unit_of_measurement="hp"
            ),
            make_state("sensor.grid_power_no_unit", device_class="power"),
            make_state("sensor.energy", device_class="energy", unit_of_measurement="W"),
            make_state("binary_sensor.template"),
            make_state(
                "sensor.state_class_only", device_class="power", unit_of_measurement="W"
            ),
        ],
    )

    assert option_template_sensor(owner) == [
        SELECT_NONE,
        "input_number.net_power",
        "number.net_power",
        "sensor.grid_power",
        "sensor.grid_power_kw",
        "sensor.net_power",
        "sensor.state_class_only",
        "sensor.unloaded_power",
        "sensor.unloaded_power_kw",
    ]


# ----------------------------------------------------------------------------
# SolarCharger's own entities
# ----------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("option_builder", "entity_id", "attributes"),
    [
        pytest.param(
            option_presence_sensor,
            "binary_sensor.sc_presence",
            {"device_class": "presence"},
            id="presence_sensor",
        ),
        pytest.param(
            option_template_binary_sensor,
            "binary_sensor.sc_flag",
            {},
            id="template_binary_sensor",
        ),
        pytest.param(option_weather_provider, "weather.sc_weather", {}, id="weather"),
        pytest.param(
            option_template_sensor,
            "number.sc_charger1_charge_limit_monday",
            {"unit_of_measurement": "W"},
            id="template_sensor",
        ),
        pytest.param(
            option_template_sensor,
            "sensor.sc_charger1_consumed_power",
            {"device_class": "power", "unit_of_measurement": "W"},
            id="power_sensor",
        ),
    ],
)
def test_own_entities_are_not_offered(
    monkeypatch: pytest.MonkeyPatch,
    option_builder: Callable[[SimpleNamespace], list[str]],
    entity_id: str,
    attributes: dict[str, str],
) -> None:
    """An entity that would otherwise qualify is excluded when SolarCharger created it."""
    owner = make_owner(
        monkeypatch,
        registry_entries=[make_registry_entry(entity_id, platform=DOMAIN_SC)],
        states=[make_state(entity_id, **attributes)],
    )

    assert option_builder(owner) == [SELECT_NONE]


# ----------------------------------------------------------------------------
# option_start_state()
# ----------------------------------------------------------------------------
def test_start_state_options() -> None:
    """Start state options are the fixed StartState list."""
    assert option_start_state(SimpleNamespace()) == START_STATE_LIST


# ----------------------------------------------------------------------------
# SolarChargerSelectEntity
# ----------------------------------------------------------------------------
def test_options_come_from_option_builder() -> None:
    """The options property calls the builder with the entity itself."""
    entity = make_select_entity()

    assert entity.options == [SELECT_NONE, "binary_sensor.car_present"]
    entity._get_option_list.assert_called_once_with(entity)  # noqa: SLF001


@pytest.mark.parametrize(
    ("current_option", "expected"),
    [
        pytest.param(
            "binary_sensor.car_present",
            [SELECT_NONE, "binary_sensor.car_present"],
            id="current_already_offered",
        ),
        pytest.param(
            "binary_sensor.no_longer_offered",
            [
                SELECT_NONE,
                "binary_sensor.car_present",
                "binary_sensor.no_longer_offered",
            ],
            id="current_kept_when_filtered_out",
        ),
    ],
)
def test_options_keep_current_option(current_option: str, expected: list[str]) -> None:
    """A current choice that no longer passes the filter stays selectable, so its state is kept."""
    entity = make_select_entity()
    entity._attr_current_option = current_option  # noqa: SLF001

    assert entity.options == expected
    assert entity.state == current_option


@pytest.mark.parametrize(
    ("option", "expected"),
    [
        pytest.param(SELECT_NONE, None, id="none_clears_selection"),
        pytest.param(
            "binary_sensor.car_present", "binary_sensor.car_present", id="entity"
        ),
    ],
)
async def test_select_option(option: str, expected: str | None) -> None:
    """Selecting None clears the option, anything else is stored as-is."""
    entity = make_select_entity()

    await entity.async_select_option(option)

    assert entity.current_option == expected
    entity.update_ha_state.assert_called_once()


@pytest.mark.parametrize(
    ("is_restore_state", "last_state", "expected"),
    [
        pytest.param(
            True,
            SimpleNamespace(state="device_tracker.car"),
            "device_tracker.car",
            id="restores_last_state",
        ),
        pytest.param(True, None, DEFAULT_OPTION, id="no_last_state_uses_default"),
        pytest.param(
            True, SimpleNamespace(state="unknown"), None, id="restores_empty_selection"
        ),
        pytest.param(
            True, SimpleNamespace(state="unavailable"), None, id="restores_unavailable"
        ),
        pytest.param(
            False,
            SimpleNamespace(state="device_tracker.car"),
            DEFAULT_OPTION,
            id="restore_disabled_uses_default",
        ),
    ],
)
async def test_added_to_hass_restores_option(
    is_restore_state: bool, last_state: SimpleNamespace | None, expected: str | None
) -> None:
    """On start the last state is restored if enabled and available, else the default."""
    entity = make_select_entity(is_restore_state=is_restore_state)
    entity.async_get_last_state = AsyncMock(return_value=last_state)

    await entity.async_added_to_hass()

    assert entity.current_option == expected
