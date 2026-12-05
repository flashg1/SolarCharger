"""Support basic HA state requests."""

from collections.abc import Callable
from datetime import date, datetime, time
import logging
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.const import (
    ATTR_DEVICE_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_HOME,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant, ServiceResponse, State
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntry, DeviceRegistry
from homeassistant.helpers.entity_registry import RegistryEntry
from homeassistant.util.dt import as_local, utcnow

from ..const import (
    DATETIME,
    EVENT_ATTR_ACTION,
    EVENT_ATTR_NEW_VALUE,
    EVENT_ATTR_OLD_VALUE,
    HA_SUN_ENTITY,
    NUMBER,
    SOLAR_CHARGER_COORDINATOR_EVENT,
)
from ..exceptions.entity_exception import EntityExceptionError
from ..helpers.utils import get_next_sunrise_time, get_next_sunset_time

# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
_LOGGER = logging.getLogger(__name__)


# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
class ScState:
    """Base class for HA entity state."""

    def __init__(
        self,
        hass: HomeAssistant,
        caller: str,
    ) -> None:
        """Initialize the HaState instance."""

        self._hass = hass
        self.caller = caller

    # ----------------------------------------------------------------------------
    def get_ha(self) -> HomeAssistant:
        """Get Home Assistant instance."""

        return self._hass

    # ----------------------------------------------------------------------------
    # Time utils
    # ----------------------------------------------------------------------------
    def get_utc_datetime(self) -> datetime:
        """Get the current time in UTC."""

        return utcnow()

    # ----------------------------------------------------------------------------
    def convert_utc_to_local_datetime(self, utc_dt: datetime) -> datetime:
        """Convert a UTC datetime to the HA local timezone."""

        return as_local(utc_dt)

    # ----------------------------------------------------------------------------
    def get_local_timezone(self) -> ZoneInfo:
        """Get the HA timezone."""

        return ZoneInfo(self._hass.config.time_zone)

    # ----------------------------------------------------------------------------
    def get_local_datetime(self) -> datetime:
        """Get the current time in the HA timezone."""

        return datetime.now(self.get_local_timezone())

    # ----------------------------------------------------------------------------
    def combine_local_date_time(self, local_date: date, local_time: time) -> datetime:
        """Combine local date and time."""

        return datetime.combine(
            local_date,
            local_time,
            tzinfo=self.get_local_timezone(),
        )

    # ----------------------------------------------------------------------------
    def parse_local_datetime(self, datetime_str: str) -> datetime:
        """Parse a datetime string in the HA local timezone."""

        # Stored string is in ISO format UTC or local (eg. 2025-12-28T05:51:05+00:00).
        # Convert to local timezone (eg. 2025-12-28 16:51:05+11:00)
        try:
            return datetime.fromisoformat(datetime_str).astimezone(
                self.get_local_timezone()
            )

        # OverflowError exception: date value out of range
        # The root cause of the issue is the .astimezone() shift combined with
        # boundary dates (like year 0001 or 9999), eg. uninitialised entity
        # value datetime.min from HA database.
        # When datetime.fromisoformat() successfully reads a string, it creates
        # a valid UTC object. However, when .astimezone() attempts to shift
        # that time into your Home Assistant local timezone, it can push the
        # year past Python's hard limits (below 0001 or above 9999), triggering
        # the OverflowError.
        except OverflowError as e:
            raise ValueError(
                f"Datetime shifts out of supported Python range (0001-9999): {e}"
            ) from e

    # ----------------------------------------------------------------------------
    def parse_local_time(self, time_str: str) -> time:
        """Parse a time string in the HA local timezone."""

        # eg. time_str = '00:00:00'
        # return datetime.strptime(time_str, "%H:%M:%S").time()
        return time.fromisoformat(time_str)

    # ----------------------------------------------------------------------------
    # ----------------------------------------------------------------------------
    def get_entity_entry(self, entity_id: str) -> RegistryEntry | None:
        """Get entity entry from entity registry."""

        entity_registry = er.async_get(self._hass)
        return entity_registry.async_get(entity_id)

    # ----------------------------------------------------------------------------
    def get_device_entry(self, entity_id: str) -> DeviceEntry | None:
        """Get DeviceEntry for entity from device registry."""
        device_entry: DeviceEntry | None = None

        entity_entry = self.get_entity_entry(entity_id)
        if entity_entry:
            device_id = entity_entry.device_id
            if device_id:
                device_registry: DeviceRegistry = dr.async_get(self._hass)
                device_entry = device_registry.async_get(device_id)

        return device_entry

    # ----------------------------------------------------------------------------
    # ----------------------------------------------------------------------------
    def _get_entity_state(
        self, entity_id: str | None, parser_fn: Callable | None = None
    ) -> State | None:
        """Get the state of the entity for a given entity."""

        if entity_id is None:
            raise ValueError("Cannot get entity state because entity ID is None")
        state = self._hass.states.get(entity_id)
        if state is None:
            # _LOGGER.debug("State not found for entity %s", entity_id)
            return None

        return state

    # ----------------------------------------------------------------------------
    def _get_entity_value(
        self, entity_id: str | None, parser_fn: Callable | None = None
    ) -> Any | None:
        """Get the state of the entity for a given entity. Can be parsed."""

        # Python got confused and call _get_entity_state() in ha_device.py
        state: State | None = self._get_entity_state(entity_id)
        if state is None:
            return None

        try:
            return parser_fn(state.state) if parser_fn else state.state
        except ValueError:
            _LOGGER.warning(
                "State for entity %s can't be parsed: %s", entity_id, state.state
            )
            return None

    # ----------------------------------------------------------------------------
    def get_state_string(self, entity_id: str) -> str | None:
        """Get entity state string."""
        state_str: str | None = None

        try:
            state_str = self._get_entity_value(entity_id)
        except ValueError as e:
            _LOGGER.debug(
                "%s: Failed to get state string for entity '%s': '%s'",
                self.caller,
                entity_id,
                e,
            )

        # _LOGGER.debug("%s: '%s' = '%s'", self.caller, entity_id, state_str)

        return state_str

    # ----------------------------------------------------------------------------
    def get_number(self, entity_id: str) -> float | None:
        """Get float object."""

        state_str = self.get_state_string(entity_id)
        if state_str is None or state_str in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            _LOGGER.debug(
                "%s: Cannot get number: entity='%s', value='%s'",
                self.caller,
                entity_id,
                state_str,
            )
            return None

        try:
            return float(state_str)
        except (ValueError, TypeError) as e:
            _LOGGER.warning(
                "%s: Failed to parse state '%s' for entity '%s': %s",
                self.caller,
                state_str,
                entity_id,
                e,
            )
            return None

    # ----------------------------------------------------------------------------
    def get_number_or_abort(self, entity_id: str) -> float:
        """Get number object."""

        num = self.get_number(entity_id)
        if num is None:
            raise EntityExceptionError(f"Cannot get number for entity '{entity_id}'")

        return num

    # ----------------------------------------------------------------------------
    def get_integer(self, entity_id: str) -> int | None:
        """Get int object."""

        num: float | None = self.get_number(entity_id)
        if num is None:
            return None

        return int(num)

    # ----------------------------------------------------------------------------
    def get_string(self, entity_id: str) -> str | None:
        """Get string object."""

        state_str = self.get_state_string(entity_id)
        if state_str is None:
            _LOGGER.debug(
                "%s: Cannot get string for entity '%s'",
                self.caller,
                entity_id,
            )
            return None

        return state_str

    # ----------------------------------------------------------------------------
    def get_boolean(self, entity_id: str) -> bool | None:
        """Get boolean object."""

        state_str = self.get_state_string(entity_id)
        if state_str is None:
            _LOGGER.debug(
                "%s: Cannot get boolean for entity '%s'",
                self.caller,
                entity_id,
            )
            return None

        return state_str == STATE_ON

    # ----------------------------------------------------------------------------
    def get_boolean_or_abort(self, entity_id: str) -> bool:
        """Get boolean object."""

        state_str = self.get_boolean(entity_id)
        if state_str is None:
            raise EntityExceptionError(f"Cannot get boolean for entity '{entity_id}'")

        return state_str

    # ----------------------------------------------------------------------------
    def get_datetime(self, entity_id: str) -> datetime | None:
        """Get datetime object."""

        state_str = self.get_state_string(entity_id)
        if state_str is None:
            _LOGGER.debug(
                "%s: Cannot get datetime for entity '%s'",
                self.caller,
                entity_id,
            )
            return None

        try:
            return self.parse_local_datetime(state_str)
        except (ValueError, TypeError) as e:
            _LOGGER.warning(
                "%s: Failed to parse state '%s' for entity '%s': %s",
                self.caller,
                state_str,
                entity_id,
                e,
            )
            return None

    # ----------------------------------------------------------------------------
    def get_time(self, entity_id: str) -> time | None:
        """Get time object."""

        state_str = self.get_state_string(entity_id)
        if state_str is None:
            _LOGGER.debug(
                "%s: Cannot get time for entity '%s'",
                self.caller,
                entity_id,
            )
            return None

        try:
            return self.parse_local_time(state_str)
        except (ValueError, TypeError) as e:
            _LOGGER.warning(
                "%s: Failed to parse state '%s' for entity '%s': %s",
                self.caller,
                state_str,
                entity_id,
                e,
            )
            return None

    # ----------------------------------------------------------------------------
    def indirect_get_device_presence(self, entity_id_ptr: str) -> bool | None:
        """Get device presence indirectly via pointer entity."""
        device_presence: bool | None = None

        entity_id = self.get_string(entity_id_ptr)
        if (
            entity_id is not None
            and (state_str := self.get_state_string(entity_id)) is not None
        ):
            device_presence = state_str in (STATE_ON, STATE_HOME)
        else:
            _LOGGER.error(
                "%s: Presence sensor not set or not available: pointer='%s'",
                self.caller,
                entity_id_ptr,
            )

        return device_presence

    # ----------------------------------------------------------------------------
    def indirect_get_boolean(self, entity_id_ptr: str) -> bool | None:
        """Get boolean value indirectly via pointer entity."""
        boolean: bool | None = None

        entity_id = self.get_string(entity_id_ptr)
        if (
            entity_id is not None
            and (boolean := self.get_boolean(entity_id)) is not None
        ):
            pass
        else:
            _LOGGER.error(
                "%s: Boolean entity not set or not available: pointer='%s'",
                self.caller,
                entity_id_ptr,
            )

        return boolean

    # ----------------------------------------------------------------------------
    def indirect_get_number(self, entity_id_ptr: str) -> float | None:
        """Get number value indirectly via pointer entity."""
        number: float | None = None

        entity_id = self.get_string(entity_id_ptr)
        if entity_id is not None and (number := self.get_number(entity_id)) is not None:
            pass
        else:
            _LOGGER.error(
                "%s: Number entity not set or not available: pointer='%s'",
                self.caller,
                entity_id_ptr,
            )

        return number

    # ----------------------------------------------------------------------------
    async def async_ha_call(
        self,
        domain_name: str,
        service_name: str,
        service_data: dict[str, Any],
        target: dict[str, Any] | None = None,
        return_response: bool = False,
    ) -> ServiceResponse:
        """HA service call for entity."""

        try:
            # Call the Home Assistant service
            return await self._hass.services.async_call(
                domain=domain_name,
                service=service_name,
                service_data=service_data,
                blocking=True,
                target=target,
                return_response=return_response,
            )
        except (ValueError, RuntimeError, TimeoutError) as e:
            _LOGGER.warning(
                "%s: Failed %s %s: data='%s': %s",
                self.caller,
                domain_name,
                service_name,
                service_data,
                e,
            )

    # ----------------------------------------------------------------------------
    async def async_set_datetime(self, entity_id: str, val: datetime) -> None:
        """Set datetime entity.

        See https://www.home-assistant.io/integrations/datetime/
        """

        domain_name = DATETIME
        service_name = "set_value"
        service_data: dict[str, Any] = {
            "entity_id": entity_id,
            "datetime": val.isoformat(),
        }
        await self.async_ha_call(domain_name, service_name, service_data)

    # ----------------------------------------------------------------------------
    async def async_set_number(self, entity_id: str, num: float) -> None:
        """Set number entity."""

        domain_name = NUMBER
        service_name = "set_value"
        service_data: dict[str, Any] = {
            "entity_id": entity_id,
            "value": num,
        }
        await self.async_ha_call(domain_name, service_name, service_data)

    # ----------------------------------------------------------------------------
    async def async_set_integer(self, entity_id: str, num: int) -> None:
        """Set integer entity."""

        await self.async_set_number(entity_id, float(num))

    # ----------------------------------------------------------------------------
    async def async_ha_entity_call(
        self, domain_name: str, service_name: str, entity_id: str
    ) -> None:
        """HA service call for entity."""

        service_data: dict[str, Any] = {"entity_id": entity_id}
        await self.async_ha_call(domain_name, service_name, service_data)

    # ----------------------------------------------------------------------------
    async def async_press_button(self, entity_id: str) -> None:
        """Press button entity."""

        await self.async_ha_entity_call("button", "press", entity_id)

    # ----------------------------------------------------------------------------
    async def async_turn_switch(self, entity_id: str, turn_on: bool) -> None:
        """Turn switch on or off."""

        service_name = SERVICE_TURN_ON if turn_on else SERVICE_TURN_OFF
        await self.async_ha_entity_call("switch", service_name, entity_id)

    # ----------------------------------------------------------------------------
    async def async_poll_entity_id(self, entity_id: str) -> None:
        """Force HA to get latest update for entity."""

        await self.async_ha_entity_call("homeassistant", "update_entity", entity_id)

    # ----------------------------------------------------------------------------
    # Utils
    # ----------------------------------------------------------------------------
    def get_sun_state_or_abort(self) -> State:
        """Get sun state or abort."""
        sun_state: State | None = self._get_entity_state(HA_SUN_ENTITY)
        if sun_state is None:
            raise ValueError(f"{self.caller}: Failed to get sun state")
        # _LOGGER.debug("%s: Sun state: %s", self.caller, sun_state)

        return sun_state

    # ----------------------------------------------------------------------------
    def is_daytime(self) -> bool:
        """Return true if within daylight hours."""

        sun_state = self.get_sun_state_or_abort()
        next_sunrise = get_next_sunrise_time(self.caller, sun_state)
        next_sunset = get_next_sunset_time(self.caller, sun_state)
        return next_sunrise > next_sunset

    # ----------------------------------------------------------------------------
    def is_time_between_sunset_and_midnight(self) -> bool:
        """Time between sunset and mid-night is considered to be tomorrow."""

        sun_state = self.get_sun_state_or_abort()
        next_sunset = get_next_sunset_time(self.caller, sun_state)
        now_time = self.get_local_datetime()
        today_sunset = self.combine_local_date_time(now_time.date(), next_sunset.time())

        return now_time > today_sunset

    # ----------------------------------------------------------------------------
    def emit_solarcharger_event(
        self, device_id: str, action: str, new_val: float, old_val: float | None = None
    ) -> None:
        """Emit an event to Home Assistant's device event log."""

        data: dict[str, Any] = {
            ATTR_DEVICE_ID: device_id,
            EVENT_ATTR_ACTION: action,
            EVENT_ATTR_NEW_VALUE: new_val,
        }
        if old_val is not None:
            data[EVENT_ATTR_OLD_VALUE] = old_val

        self._hass.bus.async_fire(SOLAR_CHARGER_COORDINATOR_EVENT, data)

        _LOGGER.debug(
            "Emitted SolarCharger event: action=%s, new_value=%s, old_value=%s",
            action,
            new_val,
            old_val,
        )

    # ----------------------------------------------------------------------------
    # Local device utils
    # ----------------------------------------------------------------------------
