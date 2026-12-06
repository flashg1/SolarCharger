# Changelog

## v0.13.4 2026-10-18
### Breaking change
- Reminder: If upgrading from v0.12.0 or prior, please follow instructions [here](https://github.com/flashg1/SolarCharger/wiki/Installation#keep-current-config-and-history-when-updating-solarcharger) if you would like to keep current config and history, or just [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) to reconfigure from scratch if you have minimal configuration.
### Fix
- For Tesla BLE MQTT docker, wait for cable-connect sensor update so that new charge session can be triggered.
### New feature
- In addition to ping, NMap device tracker entity can also be applied to "Device presence sensor" to ensure correct cable connection state.
- For Tesla BLE MQTT docker and others, [update HA 15 times](https://github.com/flashg1/SolarCharger/wiki/FAQ#update-ha-15-times-on-presence-detection) to ensure correct cable connection state when car enters or leaves garage.
### Improvement
- Rearranged schedule card entity display order.
- "Supply net power sensor" entity must have power unit defined in order to qualify for selection.
- Improved SolarCharger card UI for entity selection filter and picker.
- Added unit tests for select platform.
- When getting context data, goal.new_charge_limit already has correct value from device or from schedule.

## v0.13.3 2026-10-13
### Breaking change
- Reminder: If upgrading from v0.12.0 or prior, please follow instructions [here](https://github.com/flashg1/SolarCharger/wiki/Installation#keep-current-config-and-history-when-updating-solarcharger) if you would like to keep current config and history, or just [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) to reconfigure from scratch if you have minimal configuration.
### Fix
- "Pause" state to use charge limit from schedule goal instead of from device because device might not be up-to-date.
- Start charger at midnight to check today's new charge limit if "Schedule charge" is enabled and charger is not running. **IMPORTANT:** Please set "Start state" to "Auto" and disable "Fast charge mode" to avoid unexpected charging at midnight. Turn off "Schedule charge" if midnight charge limit check is not required.
### Improvement
- Changed SOC from int to float.

## v0.13.2 2026-10-11
### Breaking change
- Reminder: If upgrading from v0.12.0 or prior, please follow instructions [here](https://github.com/flashg1/SolarCharger/wiki/Installation#keep-current-config-and-history-when-updating-solarcharger) if you would like to keep current config and history, or just [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) to reconfigure from scratch if you have minimal configuration.
### Fix
- Fixed net allocated power never updates and charger stuck in pause when "Power monitor duration"=0 [#35](https://github.com/flashg1/SolarCharger/issues/35). Thanks @shuch3ng.
- Allow OCPP to set current when in SuspendedEVSE state [#37](https://github.com/flashg1/SolarCharger/issues/37). Thanks @blakegonzales.

## v0.13.1 2026-10-02
### Breaking change
- Reminder: If upgrading from v0.12.0 or prior, please follow instructions [here](https://github.com/flashg1/SolarCharger/wiki/Installation#keep-current-config-and-history-when-updating-solarcharger) if you would like to keep current config and history, or just [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) to reconfigure from scratch if you have minimal configuration.
- Renamed "Discharge" state to "Supply" state.
### Improvement
- Enhanced reduce charge limit difference between days to always consider tomorrow's charge limit as well as 3 days ahead.

## v0.13.0 2026-09-17
### Breaking change
- **IMPORTANT: MAJOR CHANGE:** All SolarCharger entities have been renamed from *.solarcharger_Domain_DeviceName_EntityKey to *.sc_Domain_DeviceName_EntityKey. The objective is to reduce the length of the entity name for future scope. Please note down all your custom configs before upgrading so that you can put back those values after the upgrade. Please also note that templates using the old entity names will also need to be changed. I am sorry for the inconvenience caused. The following are some common custom configs:
  - Effective voltage
  - Max current
  - Min workable current
  - Priority
  - Start state
  - Weather provider
  - Max charge speed
  - Schedule charge
  - Sun trigger
  - Plugin trigger
  - Device presence sensor and trigger
  - Exit condition sensor and trigger
  - Default charge limits

- The behaviour of setting [Power monitor duration](https://github.com/flashg1/SolarCharger/wiki/User-guide#power-monitor-duration) = 0 second has changed. The old behaviour was to disable pause state. The new behaviour is to use realtime net allocated power to determine whether or not to enter or exit [Pause](https://github.com/flashg1/SolarCharger/wiki/User-guide#pause)/[Discharge](https://github.com/flashg1/SolarCharger/wiki/User-guide#discharge) states.
- Renamed instance count entity to instance.
- Renamed pause stats entities to stall charge stats applicable to both pause and discharge states.
- Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration).
### Fix
- Fixed allocation exception for one device aborted allocation for all devices.
- Fixed error with not able to reconfigure OCPP settings.
### New feature
- Added [power source](https://github.com/flashg1/SolarCharger/wiki/User-guide#supply-cap) support.
### Improvement
- Do not turn off OCPP charger when in pause state.
- Removed dependency on card-mod for charge schedule heading colour.

## v0.12.0 2026-09-11
### Breaking change
- Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration).
- Renamed "Presence trigger" switch to "Device presence trigger". Please check your setting for this switch.
- Renamed "End on condition" switch to "Exit condition trigger". Please check your setting for this switch.
- Removed charge limit and end time from global defaults, and enabled for each device instead. See [SolarCharger cards](https://github.com/flashg1/SolarCharger/wiki/User-interface#solarcharger-cards).
- Removed global defaults "Delta allocated power".
- Added global defaults "Net allocated power" which shows power available to SC for allocation.
### Fix
- Minor fixes to do with exception handling.
### New feature
- Added [SolarCharger cards](https://github.com/flashg1/SolarCharger/wiki/User-interface#solarcharger-cards).
### Improvement
- Assigned dedicated icons for most diagnostic entities.
- Refactored coordinator. Moved weather and allocator to global default subentry device.
- Refactored sc_option_state on how most internal entity IDs are requested by caching the IDs in single dictionary.
- Moved charge limit/end time entities from global defaults to local internal entities.

## v0.11.0 2026-08-29
### Breaking change
- Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration).
- Added charger step current list entity.
### Fix
- Fixed issue with invalid power factor validation.
- Fixed charger not exiting pause state when at charge limit.
- Do not call update_ha_state() when restoring values in async_added_to_hass() after reboot.
### New feature
- Support [configurable charger step current](https://github.com/flashg1/SolarCharger/wiki/User-guide#step-current-list).
### Improvement
- Added unit tests for tesla_custom charger, user custom charger, charge loop, scheduler, start state, controller, coordinator, config flow, options flow and solar_charge.
- Global defaults "Delta allocated power" now shows power available to SC for allocation.
- Added config_options_flow unit tests.
- Support HA v2026.9.1 device_registry.async_get_device_by_identifier() and legacy async_get_device().
- Improved overridable entity configuration.
- Made charger on/off switch and get/set current overridable for all devices.
- Added PowerAllocator unit tests.

## v0.10.7 2026-08-28
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.9.0 or prior.
### Fix
- Fixed "date value out of range" OverflowError exception. Thanks @luisfosoares

## v0.10.6 2026-08-26
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.9.0 or prior.
### New feature
- [Geely Connect](https://github.com/YossiKon/geely-connect) beta release. Current can only be adjusted by charger and not car.
- [Volvo](https://www.home-assistant.io/integrations/volvo) beta release. Current can only be adjusted by charger and not car.
- [MG SAIC](https://github.com/townsmcp/mg-saic-ha) beta release. Current can only be adjusted by charger and not car.

## v0.10.5 2026-08-25
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.9.0 or prior.
### New feature
- [MySkoda](https://github.com/skodaconnect/homeassistant-myskoda) beta release. Current can only be adjusted by charger and not car.
- [BYD vehicle](https://github.com/jkaberg/hass-byd-vehicle) beta release. Current can only be adjusted by charger and not car.
- [GWM Ora](https://github.com/moryoav/ha-gwm) beta release.  Current can only be adjusted by charger and not car.
- [Hyundai Kia Connect](https://github.com/Hyundai-Kia-Connect/kia_uvo) beta release.  Current can only be adjusted by charger and not car.
### Improvement
- Removed "OCPP Central System" from "Add charger" selection.

## v0.10.4 2026-08-21
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.9.0 or prior.
### New feature
- Automatically recreate all devices following delete and re-add integration.
### Improvement
- Improved error handling when creating devices.

## v0.10.3 2026-08-12
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.9.0 or prior.
### Improvement
- Do not lend power from system priority devices.
- Ensure lender can keep minimum activation power to avoid pausing.

## v0.10.2 2026-08-09
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.9.0 or prior.
- Renamed run state names to Start, Initialise, Charge, Pause, Tidy-up and End.
### Fix
- Do not turn off external charger when car is charging away from home. Thanks @Azarius-PA
### Improvement
- Deallocate from devices that can adjust current until such time devices that cannot adjust current is paused.
- Use rebalance algorithm for both allocation and deallocation.

## v0.10.1 2026-08-06
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.9.0 or prior.
### Fix
- Fixed issue with not able to restore switch's "off" state after home assistant reboot.
- Fixed issue with self-depowered device going into pause state unexpectedly.

## v0.10.0 2026-07-23
### Breaking change
- Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration).
- Rename and migrate SC chargee entities to device entities if config files exist.
- Added overridable power factor entity.
### New feature
- Added "[Power factor](https://github.com/flashg1/SolarCharger/wiki/User-guide#power-factor)" entity for real power calculation of reactive and non-linear loads.
- Save configs to HA config/.storage directory to facilitate reload of configs after delete/re-add integration.
### Improvement
- Changing weather provider will unsubscribe previous provider before subscribing to new provider.
- Step up to max current after switching on charger in case there is no net power update.

## v0.9.0 2026-07-11
### Breaking change
- Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration).
- Renamed charge sub-state from "Self-paused" to "Self-depower".
- Renamed counter "Self-paused today" to "Self-depower today" to support device that can vary current by itself.
- Replaced "Start on pause" switch with "Start state" selector.
- Replaced "End on max consumed energy" switch with a more general "End on condition" switch.
- Removed "Max consumed energy limit" number.
- Removed "End on max consumed energy" switch.
### Fix
- Report error if Tesla car is missing device name when creating device in SC. Thanks @shuch3ng for the inspiration. [issue 30](https://github.com/flashg1/SolarCharger/issues/30)
- Fixed missing caller in state_charge.py during exception handling.
- Need to set started_max_charge=0 when switching off charger.
### New feature
- Added "Weather provider" selector and "Weather forecast" sensor in global defaults.
- If [Reduce charge limit difference](https://github.com/flashg1/SolarCharger/wiki/User-guide#reduce-charge-limit-difference) between days is enabled, then continue charge session to reduce charge limit difference for tomorrow after achieving today's end time goal.
- Added "[Start state](https://github.com/flashg1/SolarCharger/wiki/User-guide#start-state)" selector for Auto, Charge or Pause start states.
- Added "[Exit condition sensor](https://github.com/flashg1/SolarCharger/wiki/User-guide#exit-condition-sensor)" selector and "End on condition" switch.
### Improvement
- Enabled polling by default for Tesla Fleet, Tessie and Teslemetry.
- Added configurable "Wait current change" after switching on charger and set current. Default 1 second.
- Support power allocation to device that can vary current by itself without SolarCharger intervention.
- Always read current before setting new current in case device current is out of sync with SolarCharger.
- Refactored select.py to pass in available options as a class parameter.

## v0.8.3 2026-07-07
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.7.0 or prior.
### New feature
- Added "[Self-paused](https://github.com/flashg1/SolarCharger/wiki/User-guide#self-paused)" sub-state as part of "Charging" state to indicate device turned off by itself while charging.
- Added [Self-paused today](https://github.com/flashg1/SolarCharger/wiki/User-guide#self-paused-today) sensor to count number of times the device turned off by itself, eg. water heater.
### Improvement
- Refactored code for setting initial charge current.

## v0.8.2 2026-06-30
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.7.0 or prior.
### Fix
- Fix for Tesla Wall Connector charge current mismatch on startup. The fix is to set initial charge current to 6A. If SolarCharger attempts to set current to 1A after switching on Tesla Wall Connector, Tesla Wall Connector will set current to 5A causing the mismatch. Reference: [#27](https://github.com/flashg1/SolarCharger/releases/tag/v0.8.2)

## v0.8.1 2026-05-30
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.7.0 or prior.
### Improvement
- Reduced logging.
- Set default values for all Tesla APIs.
- Does deallocation when net_power > 0.
- Does rebalance when gross_power <= 0.
- Only emit new charge current if different from old.

## v0.8.0 2026-05-12
### Breaking change
- Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration).
- Changed charger starting current from 6A to min workable current. Please ensure your min workable current is set.
- Added [Min workable power pause threshold](https://github.com/flashg1/SolarCharger/wiki/User-guide#min-workable-power-pause-threshold) to local device config.
- Renamed "Min workable current exit pause percent" to [Min workable power resume threshold](https://github.com/flashg1/SolarCharger/wiki/User-guide#min-workable-power-resume-threshold) and moved from global defaults to local device config.
- Added [Max consumed energy limit](https://github.com/flashg1/SolarCharger/wiki/User-guide#max-consumed-energy-limit) and [End on max consumed energy](https://github.com/flashg1/SolarCharger/wiki/User-guide#end-on-max-consumed-energy) switch to end charge on reaching max consumed energy limit.
### Fix
- Fixed issue with not able to override pre-configured SolarCharger entity in options config flow.
### Improvement
- Chargers that requires charging at max charge speed has system priority 3 and weight 1. Priorities 0 to 4 are now reserved for SolarCharger internal use.
- Select dummy entity *.deleteme to delete entity in options config flow.
- Type 2 spaces to delete string in options config flow.
- Refactored allocator for fairer allocation to paused chargers and rebalance all active chargers.
- Made "Min workable current" overridable.
- Added [Pause on start](https://github.com/flashg1/SolarCharger/wiki/User-guide#pause-on-start) switch to monitor available solar for device that uses a lot of energy when switched on.
- Added sensor [Consumed energy today](https://github.com/flashg1/SolarCharger/wiki/User-guide#consumed-energy-today).
- Use utcnow instead of new_state.last_updated_timestamp to determine if reaching current_update_period.
- Set MedianDataState.NOT_READY on startup and exit.
- Replaced async_update_reload_and_abort() with async_update_and_abort() in config flow.
- Changed to use last_updated_timestamp instead of last_changed_timestamp for update duration calculation.
- Make it harder to enter pause state by also checking if current net_allocated_power has enough power.

## v0.7.0 2026-05-03
### Breaking change
- Due to new features introduced in this release, a new parameter "Charger current update period" is now required in the config flow. Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration). Please see [SolarCharger initial configuration](https://github.com/flashg1/SolarCharger/wiki/Installation#solarcharger-initial-configuration) for more information.
- Renamed "Allocated power" sensor to "Delta allocated power" sensor.
### New feature
- Decoupled net power update from current adjustments to,
  1) regulate current adjustments according to site requirement, and
  2) provide a larger "net allocated power" data set for median calculation in order to reliably pause/unpause charger during low solar periods.
- Charger current adjustment is now driven by net power update event, ie. no need to set "Wait net power update" interval for timer driven updates.
- Charger current adjustment is now synchronised on the "Charger current update period" across all chargers triggered by a net power update event.
### Improvement
- Introduced a configurable buffer (extra percentage of minimum workable current) to raise the exit threshold for the pause state. This prevents rapid toggling between charging and paused states in borderline scenarios.
- Added "Net allocated power data set" sensor to indicate whether data set is ready for use depending on duration of captured data.
- Added "Median net allocated power period" sensor to indicate the net power update period.
- Delta allocated power is now driven by the net power update event instead of periodic timer event.
- Synchronised charge current update across all chargers is now driven by the net power update event instead of periodic timer event.
- Used median net allocated power instead of simple moving average to ignore outliers for determining whether or not to pause/unpause charger.
- Refactored config flow for better error response and ease of maintenance.
- Improved power allocation: Devices running at max current are excluded from power allocation.
- Improved power deallocation: Devices running at zero current are excluded from power deallocation.
- Added "Median net allocated power" sensor.
- Added "Net allocated power" sensor.
- For faster charger pause/unpause response, the same power monitor data structure is now used by all machine states.
- Added missing entities for config debug logging during startup.

## v0.6.1 2026-04-26
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.5.4 or prior.
### Improvement
- Reduced debug logging.
- Refactored data models and reorganised directory structure.
- Refactored max_charge_now to avoid pausing during the night and less likely to time-drift reducing charge speed during the day.
- For scheduled night-time charging, always charge at max current without pause.
- For scheduled day-time charging, it is possible to pause and not always charge at max current.
- Added starting state to set variables once per charging session.

## v0.6.0 2026-04-20
### Breaking change
- Best to set max current locally in SolarCharger instead of reading from OCPP charger.
- Moved default charge limits from settings (cog wheel) to device configuration section for database persistence. Please reset defaults if required.
- Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration).
### New feature
- Added support for [charge priority](https://github.com/flashg1/SolarCharger/wiki/User-guide#priority).
### Fix
- Fixed issue with missing OCPP devid required to set current when running multiple OCPP chargers.
### Improvement
- "Last pause duration" now shows the running pause duration.
- Get latest data and immediately check status at beginning of charge loop.

## v0.5.4 2026-04-19
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.4.3 or prior.
### Improvement
- Included PLUG and PRESENCE device class entities for "Device presence sensor" selection.

## v0.5.3 2026-04-11
### Breaking change
- Moved "Device presence sensor" from settings (cog wheel) to device configuration section. Please reset "Device presence sensor" and turn on "Presence trigger" if required.
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.4.3 or prior.
### Improvement
- Log pause duration on pause exit.
- Log start of device detection.

## v0.5.2 2026-04-04
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.4.3 or prior.
### Fix
- Fixed issue with SolarCharger not stopping after unplugging charger in paused state.
### Improvement
- Refactored SolarCharge to handle both charging and paused states.
- Added "Pause count", "Average pause duration" and "Last pause duration" sensors for pause stats per charge session.
- Cleaned up code.

## v0.5.1 2026-04-04
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.4.3 or prior.
### Fix
- Fixed issue with SolarCharger not stopping at sunset when in paused state.
### Improvement
- Improved semaphore code to wake up and update HA on device presence detection.

## v0.5.0 2026-03-23
### Breaking change
- Changed "Allocated power" from number to sensor. Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration).
### New feature
- Added [power monitor duration](https://github.com/flashg1/SolarCharger/wiki/User-guide#power-monitor-duration) to turn off charger if average power in duration drops below "Min workable current". Requires "Min workable current" to be a non-zero value.
### Improvement
- The minimum requirement for a custom charger is the charger on/off switch entity.
- Updated run state sensor to reflect state-machine states.
- Refactored to use state machine to manage charging process.
- Added charger "Instance count", "Share allocation" and "Consumed power" sensors.
- SolarCharge class now has direct access to control entities.
- "Power allocation weight" can be zero, ie. keep current power level and not get future power allocation/deallocation.
- "Power allocation weight" and "Allocated power" entities can now be overriden in config.
- Included brand icons for SolarCharger starting with HA 2026.3.
- Included sun integration as dependency in manifest.json.

## v0.4.3 2026-03-18
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.3.13 or prior.
### New feature
- Added support for Teslemetry charger (beta release).

## v0.4.2 2026-03-14
### Breaking change
- Reminder: Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.3.13 or prior.
- With "Sun trigger" off, "Sunset elevation end trigger" will no longer stop SolarCharger.
### New feature
- With "Sun trigger" off, SolarCharger will continue to adjust current as long as there is surplus power (eg. from battery, wind turbine, etc.) irrespective of time of day. Thanks @mrblond18 for the idea.
- If all triggers are turned off (ie. Plugin trigger, Sun trigger, Schedule charge), user can now program their own automation to start and stop charger without interference from SolarCharger.

## v0.4.1 2026-03-11
### Breaking change
- Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration) if upgrading from v0.3.13 or prior.
### New feature
- Added support for [ping ICMP](https://github.com/flashg1/SolarCharger/wiki/User-guide#use-ping-to-detect-car-and-update-ha-to-get-latest-status) to detect device presence.
### Fix
- Catch possible exception converting UTC min time to local time during restore, and just set to UTC min time without conversion.
- Changed Tesla Fleet domain name from tesla to tesla_fleet.
- Fixed bug that uses the same entity to set and get charge current for esphome-tesla-ble.
### Improvement
- Added max number of allowable consecutive failures in charge loop before aborting charge.

## v0.4.0 2026-02-22
### Breaking change
- Created separate entities for get and set device charge limit. Please [delete then re-add the integration](https://github.com/flashg1/SolarCharger/wiki/Installation#how-to-delete-and-re-add-the-solarcharger-integration).
### New feature
- Added support for PedroKTFC esphome-tesla-ble charger (beta release).
### Improvement
- Improved charge loop exception handling to only increase loop count after switching on charger.
- Support setting defaults for chargers from differet manufacturers under the same domain, eg. mqtt, esphome.
- Lint ignore TRY401.
- Moved OCPP cached_property from sc_option_state to ocpp_charger.

## v0.3.13 2026-02-18
### Improvement
- Added config to set OCPP charge profile ID and stack level. Set stack level to -1 to use max stack level.
- Refactored SolarChargerEntityType.
- Log actual charging status.
- For OCPP, only adjust charge current when it is in charging state.
- Removed CALLBACK_HA_STARTED once triggered because unsubscribe is already done by HA.
- Removed OCPP set current entity.
- Removed async_load/unload from solar_charge.

## v0.3.12 2026-02-17
### Improvement
- Refactored _async_charge_device() and _async_calibrate_max_charge_speed_if_required().
- Tidied async_added_to_hass() and pretty print schedule data.
### Fix
- Fixed divide by zero issue when starting max charge speed calibration with SOC above 91%.

## v0.3.11 2026-02-14
### New feature
- Updating today or tomorrow charge schedule will trigger charger to reschedule charge if required.
### Improvement
- Tidied up ChargeController switch code.
- Refactored SolarCharge adding ChargeScheduler class.
- Moved local only entities from SolarCharge to sc_option_state.
- Refactored sc_option_state by removing _get_subentry().
- Refactored ChargeController adding SolarCharge class.
### Fix
- Fixed issue with "Reset charge limit and time" button not working.

## v0.3.10 2026-02-11
- Custom charger can now charge with only 2 controls, ie. on/off switch and set charge current.
- For custom charger, use on/off switch state to determine whether charger is charging or not.

## v0.3.9 2026-02-08
- Terminate charge task on HA stop or reconfigure.
- Track both EVENT_HOMEASSISTANT_STARTED and EVENT_HOMEASSISTANT_STOP events.
- Resume charge after HA restart.
- Refactored charger controller by moving charge control into controller.
- Removed redundant start charge button.

## v0.3.8.1 2026-02-07
- Updated doc for wait_net_power_update.

## v0.3.8 2026-02-05
- Added option to look ahead to reduce charge limit difference between days.
- Support for charge limit and end time changes while charging.
- Refactored setting charge limit.
- Provide code location causing exception.

## v0.3.8-beta3 2026-02-03
- Provide code location causing exception.
- Refactored setting charge limit.

## v0.3.8-beta2 2026-02-03
- Support for charge limit and end time changes while charging.

## v0.3.8-beta1 2026-02-02
- Added option to look ahead to reduce charge limit difference between days.

## v0.3.7 2026-02-02
- First stable release.

## v0.3beta7 2026-01-15
- Tidied up error code.
- Validate default charge limit change before saving option.
- Moved min/max charge limit configs back to Global defaults.

## v0.3beta6 2026-01-13
- Added option to set charge limit defaults in settings.
- Changed iot_class back to local_polling as it best describes SolarCharger communication with devices.

## v0.3beta5 2026-01-12
- Tidied coordinator.
- Minimal control entities.

## v0.3beta4 2026-01-11
- Set all SolarCharger entities to push-pull only.
- Force update is enabled for allocated power so update is send even if new value is same as old.

## v0.3beta3 2026-01-10
- Only accept new SOC state change when old and new states are different.
- SOC can be incorrect by 6% (approx. 1 hour) if required to charge to 100%.
- Changed main while loop delay to be same as power allocation update cycle.
- Moved third party integration update polling from power allocation update cycle to main while loop.
- Added switch to calibrate battery charge speed required for charge scheduling calculation.

## v0.3beta2 2026-01-09
- Added OPTION_CHARGEE_CHARGE_LIMIT local config entity for user custom charger.
- _is_connected() and _is_at_location() will always return true if sensors are not defined.
- Restored call to _async_update_ha() after setting new current. Update rate dependent on main_power_net update rate.
- Turning on force HA update switch will override the in-built update HA button.
- Added optional switch to force third party integration to update charging status in HA instead of using the third party integration in-built update HA button, ie. possibly removes dependency on third party integration update rate.
- Updated doc.

## v0.3beta1 2026-01-08
- Added feature to create user custom chargers and to define user control entities.

## v0.2beta15 2026-01-08
- Added reminder to set charger voltage and max current after adding charger.
- Changed schedule charge default to off.

## v0.2beta14 2026-01-07
- Make chargee_charge_limit modifiable if it is a local config entity (local device entities are not modifiable).
- Removed defaults for charger effective voltage and max current, ie. must be set before use.

## v0.2beta13 2026-01-06
- Removed charger_max_current and chargee_charge_limit from global default entities.
- Set next session time on exit if sun start elevation trigger is off.
- Fixed issue with incorrect check for at home status when scheduling next session.
- Updated config entity descriptions.
- Refactored required local device config entities.

## v0.2beta12 2026-01-05
- Only schedule next charge session if car is connected and at location.
- _get_schedule_data() to check if session started by timer or to scheule next session.
- Need to compare next_start_elevation_trigger_time with now_time.
- Tested MQTT BLE plugin/unplug triggers. Plugin trigger needs external automation to ping car.

## v0.2beta11 2026-01-04
- Fixed today's start time before sunrise not scheduled issue.
- Increase today charge limit if today has no end time, and tomorrow has end time and bigger charge limit.

## v0.2beta10 2026-01-03
- Do not reset next charge time if charge schedule is disabled.
- Fixed Hassfest validation DEPENDENCIES issue.

## v0.2beta9 2026-01-03
- Number slow update by polling fixed by update_ha_state() when setting number.
- Changed SWITCH_SCHEDULE_CHARGE class from SolarChargerSwitchEntity to SolarChargerSwitchAction.

## v0.2beta8 2026-01-02
- Added switch to enable/disable plug in trigger.
- Added switch to enable/disable sun elevation trigger.

## v0.2beta7 2025-12-31
- Support for Tesla MQTT BLE API with initial testing ok.
- Added support for Tesla Fleet and Tessie APIs but not tested.
- Only calculate tomorrow charge schedule if battery SOC is known.

## v0.2beta6 2025-12-31
- Give extra 1 hour if required to charge to 100%.
- Calculate charge schedule data for today or tomorrow if session is started by timer.

## v0.2beta5 2025-12-30
- Determine if session is started by timer.
- Refactored controller.py and added tracker.py.
- Always set next charge time on exit.

## v0.2beta4 2025-12-29
- Fixed incorrect buttons.py lib path.

## v0.2beta3 2025-12-27
- Just-in-time charge scheduling.
- Persist datetime and time entities across reboots.
- Test scheduling next charge session.

## v0.2beta2 2025-12-25
- Tested setting daily charge limit.
- Refactored code to determine hidden entities.
- Created entities for schedule charging.

## v0.2beta1 2025-12-23
- Refactor get_device_domain() and get_device_api_entities().
- Set device default values from CHARGE_API_DEFAULT_VALUES.
- Added configurable min/max charge limits.
- Added reconfigure flow description.
- Moved wait_net_power_update from subentry options flow to config flow.

## v0.1beta11 2025-12-22
- Added change log.
- Updated doc.

## v0.1beta10 2025-11-11
### Improvement
- Updated doc.
- Added fast charge switch.
### Fix
- Worked around issue with calculating offset time from sun elevation by using in-built sun triggers.

## v0.1beta6 2025-11-07
- All triggers will use switch to turn on charger in controller.
- Tested charger plug in sensor.
- Fixed async_track_sunrise() not coroutine issue.
- Calculate time offset for sunrise/sunset triggers.

## v0.1beta4 2025-11-06
- Tested ok with OCPP simulator.
- Allow customised hidden configs. Unhide config entities used by local device.
- Event driven charger current adjustment from net power to allocated power updates.

## v0.1beta3 2025-11-02
- Pick the right domain for integration with more than one config entries in device info.
- Disabled device local config entities. User needs to manually enable if required.
- Create global defaults on first start.
- Tidied up subentry config name.
- Calculate charger allocated power from net power.

## v0.1beta1 2025-10-31
- Added hacs workflow.
- Completed basic charge control test run.
- Save global defaults and device local config in subentry options dictionary.
- Use subentry flow to define charger devices, with each subentry defining one device.
- Use config flow to define feedback loop power, ie. net power.

## v0.1beta0 2025-09-30
- Creation.
