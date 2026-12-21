"""Whether an appliance is running, as Appliance AutoNotify has worked it out, for dashboard cards and automations"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import callback

from .entity import ApplianceEntity

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .watcher import ApplianceWatcher

# told by the watcher, with nothing to fetch
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([RunningSensor(hass, entry, entry.runtime_data)])


class RunningSensor(ApplianceEntity, BinarySensorEntity):
    """On while a cycle is under way, through pauses and the grace period, found by its translation key, `running`, as
    Animated Appliance & Energy Cards find it"""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, watcher: ApplianceWatcher) -> None:
        super().__init__(hass, entry, "running")
        self._watcher = watcher
        self._attr_is_on = watcher.running

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._watcher.async_add_listener(self._changed))

    @callback
    def _changed(self) -> None:
        self._attr_is_on = self._watcher.running
        self.async_write_ha_state()
