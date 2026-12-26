"""The Home Assistant releases before devices were linked, and an entity without a device"""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock, patch

from homeassistant.const import CONF_TYPE

from custom_components.appliance_autonotify import compat
from custom_components.appliance_autonotify.const import DOMAIN, TYPE_DISCOVERY
from custom_components.appliance_autonotify.entity import ApplianceEntity
from tests.ha_testing import MockConfigEntry

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def test_device_by_identifier_before_devices_were_linked() -> None:
    """An identifier was unique across config entries, so the entry isn't asked about"""
    registry = MagicMock()
    with patch.object(compat, "LINKED_DEVICES", False):
        found = compat.device_by_identifier(registry, (DOMAIN, "01ENTRY"), "01ENTRY")
    registry.async_get_device.assert_called_once_with(identifiers={(DOMAIN, "01ENTRY")})
    assert found is registry.async_get_device.return_value


def test_device_entries_before_devices_were_linked() -> None:
    device: Any = SimpleNamespace(config_entries={"01ENTRY", "01PLUG"})
    with patch.object(compat, "LINKED_DEVICES", False):
        assert compat.device_entries(device) == {"01ENTRY", "01PLUG"}


async def test_entity_without_a_device(hass: HomeAssistant) -> None:
    """Watched through nothing that has a device, so its entities have none"""
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_TYPE: TYPE_DISCOVERY})
    entry.add_to_hass(hass)
    entity = ApplianceEntity(hass, entry, "status")
    assert entity.unique_id == f"{entry.entry_id}_status"
    assert entity.device_info is None
    assert entity.device_entry is None
