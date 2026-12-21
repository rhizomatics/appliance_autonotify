"""The device of each appliance's entry, alongside the device Home Assistant already has for it"""

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.appliance_autonotify.compat import LINKED_DEVICES
from custom_components.appliance_autonotify.const import DOMAIN
from custom_components.appliance_autonotify.diagnostics import async_get_config_entry_diagnostics
from tests.ha_testing import MockConfigEntry

from .conftest import add_appliance, setup_watcher

pytestmark = pytest.mark.skipif(not LINKED_DEVICES, reason="Home Assistant before devices were linked")


def entry_device(hass: HomeAssistant, entry: MockConfigEntry) -> dr.DeviceEntry:
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert len(devices) == 1
    return devices[0]


async def test_device_kept_from_before_is_removed(hass: HomeAssistant) -> None:
    """An appliance watched through its own integration has no device of its own now, its entities going on the
    appliance's own device. One kept from an earlier version, linked to the appliance's by their identifiers, is
    removed, and the entities on it moved first, so they keep their entity ids"""
    appliance = add_appliance(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Dishwasher",
        unique_id=appliance.device_id,
        data={"device_id": appliance.device_id},
        minor_version=3,
    )
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    old = devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("home_connect", "BOSCH-1")}, name="Dishwasher"
    )
    support = er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        f"{entry.entry_id}_support",
        suggested_object_id="dishwasher_support",
        config_entry=entry,
        device_id=old.id,
    )

    assert await async_setup_component(hass, "notify", {})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert dr.async_entries_for_config_entry(devices, entry.entry_id) == []
    assert devices.async_get(old.id) is None
    moved = er.async_get(hass).async_get(support.entity_id)
    assert moved is not None
    assert moved.device_id == appliance.device_id


async def test_device_goes_with_its_entry(hass: HomeAssistant) -> None:
    entry, _ = await setup_power(hass, plug=True)
    device_id = entry_device(hass, entry).id

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert dr.async_get(hass).async_get(device_id) is None


async def setup_power(hass: HomeAssistant, plug: bool) -> tuple[MockConfigEntry, str | None]:
    plug_id: str | None = None
    if plug:
        source = MockConfigEntry(domain="shelly")
        source.add_to_hass(hass)
        device = dr.async_get(hass).async_get_or_create(
            config_entry_id=source.entry_id, identifiers={("shelly", "plug-1")}, name="Washer Plug"
        )
        plug_id = device.id
        er.async_get(hass).async_get_or_create(
            "sensor", "shelly", "plug-1-power", suggested_object_id="washer_power", device_id=device.id
        )
    # once the sensor is registered, which would otherwise be given another entity id
    hass.states.async_set("sensor.washer_power", "0", {"unit_of_measurement": "W"})
    entry = MockConfigEntry(
        domain=DOMAIN, title="Washer", data={"type": "power"}, options={"power_entity": "sensor.washer_power"}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, plug_id


async def test_device_config_entries_not_read_where_deprecated(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """A device belongs to a single config entry from 2026.8, its `config_entries` deprecated from 2026.12 with a
    warning asking for a bug report: neither the entities on the device nor the diagnostics read it"""
    appliance = add_appliance(hass)
    await setup_watcher(hass, appliance)
    entry, _ = await setup_power(hass, plug=True)
    await async_get_config_entry_diagnostics(hass, entry)

    assert "DeviceEntry.config_entries" not in caplog.text


async def test_power_monitored_device_is_connected_through_the_plug(hass: HomeAssistant) -> None:
    entry, plug_id = await setup_power(hass, plug=True)

    device = entry_device(hass, entry)
    # other hardware, so not linked, but what the appliance is connected through
    assert device.name == "Washer"
    assert device.identifiers == {(DOMAIN, entry.entry_id)}
    assert device.via_device_id == plug_id
    assert device.manufacturer is None


async def test_power_monitored_device_without_a_plug(hass: HomeAssistant) -> None:
    entry, _ = await setup_power(hass, plug=False)

    device = entry_device(hass, entry)
    assert (device.name, device.identifiers, device.via_device_id) == ("Washer", {(DOMAIN, entry.entry_id)}, None)
