"""How well each appliance is supported, on its device: seen to work through its integration, known but not yet seen
to, or through an integration not known here and handled as well as can be"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo

from .const import SUPPORT_LEVELS

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .watcher import ApplianceWatcher

# known as the appliance is set up, with nothing to fetch
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    watcher: ApplianceWatcher = entry.runtime_data
    async_add_entities([SupportSensor(hass, entry, watcher.support)])


class SupportSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "support"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, support: str) -> None:
        self._attr_unique_id = f"{entry.entry_id}_support"
        self._attr_options = list(SUPPORT_LEVELS)
        self._attr_native_value = support
        # on the entry's own device, where Home Assistant has one for it, linked to the appliance's
        device = next(iter(dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)), None)
        if device is not None:
            self._attr_device_info = DeviceInfo(identifiers=device.identifiers, connections=device.connections)
