"""What the entities of an appliance have in common: named by their translation key, and on the appliance's device"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .compat import device_entries
from .device import entity_device

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant


class ApplianceEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, key: str) -> None:
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        device = entity_device(hass, entry)
        if device is None:
            return
        if entry.entry_id in device_entries(device):
            # the entry's own device, for an appliance known by its power
            self._attr_device_info = DeviceInfo(identifiers=device.identifiers, connections=device.connections)
        else:
            # the appliance's own device in its integration, as Home Assistant's helpers put their entities on the
            # device of what they're made from, so cards and automations find them with the appliance's own
            self.device_entry = device
