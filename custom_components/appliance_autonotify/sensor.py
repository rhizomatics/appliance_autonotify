"""How well each appliance is supported, on its device: seen to work through its integration, known but not yet seen
to, or through an integration not known here and handled as well as can be"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory

from .const import SUPPORT_LEVELS
from .entity import ApplianceEntity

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


class SupportSensor(ApplianceEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, support: str) -> None:
        super().__init__(hass, entry, "support")
        self._attr_options = list(SUPPORT_LEVELS)
        self._attr_native_value = support
