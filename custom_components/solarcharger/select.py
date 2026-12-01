"""SolarCharger select platform."""

from collections.abc import Callable
from typing import Any

from homeassistant import config_entries, core
from homeassistant.components.binary_sensor import (
    DOMAIN as BINARY_SENSOR_DOMAIN,
    BinarySensorDeviceClass,
)
from homeassistant.components.device_tracker import DOMAIN as DEVICE_TRACKER_DOMAIN
from homeassistant.components.input_number import DOMAIN as INPUT_NUMBER_DOMAIN
from homeassistant.components.number import DOMAIN as NUMBER_DOMAIN
from homeassistant.components.select import (
    # ENTITY_ID_FORMAT,
    SelectEntity,
    SelectEntityDescription,
)
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN, SensorDeviceClass
from homeassistant.components.weather import DOMAIN as WEATHER_DOMAIN
from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import State
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util.unit_conversion import PowerConverter

from .config.config_utils import get_device_config_default_value
from .const import (
    DOMAIN_SC,
    # RESTORE_ON_START_FALSE,
    RESTORE_ON_START_TRUE,
    SELECT,
    SELECT_DEVICE_PRESENCE_SENSOR,
    SELECT_EXIT_CONDITION_SENSOR,
    SELECT_NONE,
    SELECT_START_STATE,
    SELECT_SUPPLY_NET_POWER_SENSOR,
    SELECT_WEATHER_PROVIDER,
    START_STATE_LIST,
)
from .entity import SolarChargerEntity, SolarChargerEntityType, is_create_entity
from .modules.coordinator import SolarChargerCoordinator

type SELECT_OPTIONS_TYPE = Callable[[], list[str]]


# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
class SolarChargerSelectEntity(SolarChargerEntity, SelectEntity, RestoreEntity):
    """SolarCharger select base entity."""

    def __init__(
        self,
        config_item: str,
        subentry: ConfigSubentry,
        entity_type: SolarChargerEntityType,
        desc: SelectEntityDescription,
        action: SELECT_OPTIONS_TYPE,
        default_val: str,
        is_restore_state: bool,
    ) -> None:
        """Initialize the SolarCharger select entity."""
        SolarChargerEntity.__init__(self, config_item, subentry, entity_type)
        self.set_entity_id(SELECT, config_item)
        self.set_entity_unique_id(SELECT, config_item)
        self.entity_description = desc

        self._get_option_list = action
        self._default_val = default_val
        self._is_restore_state = is_restore_state

    # ----------------------------------------------------------------------------
    # More efficient to use @cached_property, but need to clear the cache when registry updates.
    # See above commented code.
    # OK for now since only get new list when changing config in GUI, so just override the options property without caching.
    # See https://developers.home-assistant.io/docs/core/entity/cached-property/
    @property
    def options(self) -> list[str]:  # type: ignore[override]
        """Return option list for selection."""
        options = self._get_option_list(self)
        # Keep the current choice even if it no longer passes the filter, otherwise
        # the state turns unknown and a working configuration is silently dropped.
        current = self._attr_current_option
        if current is not None and current not in options:
            options = [*options, current]
        return options

    # ----------------------------------------------------------------------------
    async def async_select_option(self, option: str) -> None:
        """Update the selected option and save it."""

        if option == SELECT_NONE:
            self._attr_current_option = None
        else:
            self._attr_current_option = option

        self.update_ha_state()

        # # Persist the choice to the Config Entry
        # # We copy the existing options and add/update our key
        # new_options = dict(self.config_entry.options)
        # new_options["selected_sensor"] = option

        # self.hass.config_entries.async_update_entry(
        #     self.config_entry,
        #     options=new_options
        # )

    # ----------------------------------------------------------------------------
    # See https://developers.home-assistant.io/docs/core/integration-quality-scale/rules/entity-event-setup/
    async def async_added_to_hass(self) -> None:
        """Entity about to be added to hass. Restore state and subscribe for events here if needed."""

        await super().async_added_to_hass()

        self._attr_current_option = self._default_val
        if self._is_restore_state:
            restored: State | None = await self.async_get_last_state()
            if restored is not None:
                # An empty selection is saved as "unknown", which is not an option.
                self._attr_current_option = (
                    None
                    if restored.state in (STATE_UNKNOWN, STATE_UNAVAILABLE)
                    else restored.state
                )

        # self.update_ha_state()

    #     # Listen for registry changes to refresh the list
    #     self.async_on_remove(
    #         self.hass.bus.async_listen(
    #             er.EVENT_ENTITY_REGISTRY_UPDATED,
    #             self._handle_registry_update
    #         )
    #     )

    # @callback
    # def _handle_registry_update(self, event) -> None:
    #     """Clear the cache and tell the UI to refresh."""
    #     # Check if the cache exists before trying to delete it
    #     if "options" in self.__dict__:
    #         del self.__dict__["options"]

    #     # This triggers Home Assistant to re-read the property
    #     self.async_write_ha_state()


# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
def _get_device_class(hass: core.HomeAssistant, entry: er.RegistryEntry) -> str | None:
    """Return the entity's device class, preferring the live state over the registry."""

    # The state already reflects any registry override. Without a state, a missing
    # attribute would be indistinguishable from "no device class".
    state = hass.states.get(entry.entity_id)
    if state is not None:
        return state.attributes.get("device_class")
    return entry.device_class or entry.original_device_class


# ----------------------------------------------------------------------------
def _get_unit(hass: core.HomeAssistant, entry: er.RegistryEntry) -> str | None:
    """Return the entity's unit, preferring the live state over the registry."""

    state = hass.states.get(entry.entity_id)
    if state is not None:
        return state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    return entry.unit_of_measurement


# ----------------------------------------------------------------------------
def _is_excluded(entry: er.RegistryEntry) -> bool:
    """Return True if the entry can never be offered as an option."""

    # SolarCharger's own entities are never a valid input to itself.
    return entry.disabled_by is not None or entry.platform == DOMAIN_SC


# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
def option_presence_sensor(self) -> list[str]:  # type: ignore[override]
    """Return a filtered list of entity IDs."""

    registry = er.async_get(self.hass)

    # # Filter for sensors and return their entity_ids
    # return [
    #     entry.entity_id
    #     for entry in registry.entities.values()
    #     if entry.domain == "binary_sensor"
    # ]

    target_classes = {
        BinarySensorDeviceClass.CONNECTIVITY,
        BinarySensorDeviceClass.PLUG,
        BinarySensorDeviceClass.PRESENCE,
    }
    filtered_entities = []

    for entry in registry.entities.values():
        if _is_excluded(entry):
            continue

        # Device trackers have no device class, so include them by domain alone.
        if entry.domain == DEVICE_TRACKER_DOMAIN:
            filtered_entities.append(entry.entity_id)
            continue

        if entry.domain != BINARY_SENSOR_DOMAIN:
            continue

        if _get_device_class(self.hass, entry) in target_classes:
            filtered_entities.append(entry.entity_id)

    # Legacy trackers (known_devices.yaml) have no unique_id, so they are not in the registry.
    for entity_id in self.hass.states.async_entity_ids(DEVICE_TRACKER_DOMAIN):
        if entity_id not in filtered_entities:
            filtered_entities.append(entity_id)

    return [SELECT_NONE, *sorted(filtered_entities)]


# ----------------------------------------------------------------------------
def option_start_state(self) -> list[str]:
    """Return start state options."""
    return START_STATE_LIST


# ----------------------------------------------------------------------------
def option_template_binary_sensor(self) -> list[str]:
    """Return a filtered list of entity IDs."""

    registry = er.async_get(self.hass)

    target_classes = {
        None,  # Include sensors with no device class (custom template sensors)
    }
    filtered_entities = []

    for entry in registry.entities.values():
        if _is_excluded(entry):
            continue

        # 1. Ensure it is a binary sensor
        if entry.domain != BINARY_SENSOR_DOMAIN:
            continue

        if _get_device_class(self.hass, entry) in target_classes:
            filtered_entities.append(entry.entity_id)

    return [SELECT_NONE, *sorted(filtered_entities)]


# ----------------------------------------------------------------------------
def option_weather_provider(self) -> list[str]:
    """Return a dynamic list of available weather entity IDs."""

    # Query the state machine for all entities in the weather domain
    # weather_entities = self.hass.states.async_entity_ids(WEATHER_DOMAIN)
    registry = er.async_get(self.hass)

    filtered_entities = []
    for entry in registry.entities.values():
        if _is_excluded(entry):
            continue

        # 1. Ensure it is a weather entity
        if entry.domain != WEATHER_DOMAIN:
            continue

        filtered_entities.append(entry.entity_id)

    return [SELECT_NONE, *sorted(filtered_entities)]


# ----------------------------------------------------------------------------
def option_template_sensor(self) -> list[str]:
    """Return a filtered list of entity IDs."""

    registry = er.async_get(self.hass)

    filtered_entities = []

    for entry in registry.entities.values():
        if _is_excluded(entry):
            continue

        # 1. Ensure it is a sensor or number
        if entry.domain not in [SENSOR_DOMAIN, NUMBER_DOMAIN, INPUT_NUMBER_DOMAIN]:
            continue

        # No device class (eg. custom template sensors) or power class, and in both
        # cases a unit get_supply_net_power() can convert to W.
        if _get_device_class(self.hass, entry) in (
            None,
            SensorDeviceClass.POWER,
        ) and (_get_unit(self.hass, entry) in PowerConverter.VALID_UNITS):
            filtered_entities.append(entry.entity_id)

    return [SELECT_NONE, *sorted(filtered_entities)]


# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
CONFIG_SELECT_LIST: tuple[
    tuple[
        str,
        Any,
        bool,
        SELECT_OPTIONS_TYPE,
        SolarChargerEntityType,
        SelectEntityDescription,
    ],
    ...,
] = (
    #####################################
    # Control:  entity_category=None
    # Config:   entity_category=EntityCategory.CONFIG
    # Diagnostic: entity_category=EntityCategory.DIAGNOSTIC
    #####################################
    (
        SELECT_SUPPLY_NET_POWER_SENSOR,
        SolarChargerSelectEntity,
        RESTORE_ON_START_TRUE,
        option_template_sensor,
        SolarChargerEntityType.TYPE_LOCAL_ONLY,
        SelectEntityDescription(
            key=SELECT_SUPPLY_NET_POWER_SENSOR,
            entity_category=EntityCategory.CONFIG,
        ),
    ),
    (
        SELECT_WEATHER_PROVIDER,
        SolarChargerSelectEntity,
        RESTORE_ON_START_TRUE,
        option_weather_provider,
        SolarChargerEntityType.TYPE_GLOBAL_ONLY,
        SelectEntityDescription(
            key=SELECT_WEATHER_PROVIDER,
            entity_category=EntityCategory.CONFIG,
        ),
    ),
    (
        SELECT_DEVICE_PRESENCE_SENSOR,
        SolarChargerSelectEntity,
        RESTORE_ON_START_TRUE,
        option_presence_sensor,
        SolarChargerEntityType.TYPE_LOCAL_ONLY,
        SelectEntityDescription(
            key=SELECT_DEVICE_PRESENCE_SENSOR,
            entity_category=EntityCategory.CONFIG,
        ),
    ),
    (
        SELECT_START_STATE,
        SolarChargerSelectEntity,
        RESTORE_ON_START_TRUE,
        option_start_state,
        SolarChargerEntityType.TYPE_LOCAL_ONLY,
        SelectEntityDescription(
            key=SELECT_START_STATE,
            entity_category=EntityCategory.CONFIG,
        ),
    ),
    (
        SELECT_EXIT_CONDITION_SENSOR,
        SolarChargerSelectEntity,
        RESTORE_ON_START_TRUE,
        option_template_binary_sensor,
        SolarChargerEntityType.TYPE_LOCAL_ONLY,
        SelectEntityDescription(
            key=SELECT_EXIT_CONDITION_SENSOR,
            entity_category=EntityCategory.CONFIG,
        ),
    ),
)


# ----------------------------------------------------------------------------
async def async_setup_entry(
    hass: core.HomeAssistant,
    config_entry: config_entries.ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up selects based on config entry."""
    coordinator: SolarChargerCoordinator = hass.data[DOMAIN_SC][config_entry.entry_id]

    for subentry in config_entry.subentries.values():
        # For global defaults and charger subentries
        selects: dict[str, SolarChargerSelectEntity] = {}

        for (
            config_item,
            cls,
            is_restore_state,
            action,
            entity_type,
            entity_description,
        ) in CONFIG_SELECT_LIST:
            if is_create_entity(subentry, entity_type):
                selects[config_item] = cls(
                    config_item,
                    subentry,
                    entity_type,
                    entity_description,
                    action,
                    get_device_config_default_value(subentry, config_item),
                    is_restore_state,
                )

        if len(selects) > 0:
            coordinator.device_controls[
                subentry.subentry_id
            ].controller.charge_control.entities.selects = selects
            async_add_entities(
                selects.values(),
                update_before_add=False,
                config_subentry_id=subentry.subentry_id,
            )
