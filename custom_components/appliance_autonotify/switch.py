"""Whether what an appliance has done is still to be seen to, such as laundry to hang out or dishes to put away"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON
from homeassistant.core import Context, callback
from homeassistant.helpers.restore_state import RestoreEntity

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
    async_add_entities([ToUnloadSwitch(hass, entry, entry.runtime_data)])


class ToUnloadSwitch(ApplianceEntity, SwitchEntity, RestoreEntity):
    """On from the end of a finished cycle until it's seen to, found by its translation key, `to_unload`, as Animated
    Appliance & Energy Cards find it. Switched off, from a card's tap or anywhere else, it's the same as Finished on a
    phone: the end notification is cleared everywhere and its reminders stop. Off again once the next cycle starts"""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, watcher: ApplianceWatcher) -> None:
        super().__init__(hass, entry, "to_unload")
        self._watcher = watcher
        self._attr_is_on = watcher.to_unload

    async def async_added_to_hass(self) -> None:
        # kept through a restart, however long it's left, which the cycle itself isn't
        last = await self.async_get_last_state()
        if last is not None and last.state == STATE_ON and not self._watcher.running:
            self._watcher.to_unload = True
            self._attr_is_on = True
        self.async_on_remove(self._watcher.async_add_listener(self._changed))

    @callback
    def _changed(self) -> None:
        self._attr_is_on = self._watcher.to_unload
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """To be seen to again, as by an automation, with nothing notified"""
        self._watcher.to_unload = True
        self._changed()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._watcher.async_seen_to(self._context or Context())
