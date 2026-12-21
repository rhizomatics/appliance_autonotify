"""Running and To unload, on the appliance's device, for dashboard cards such as Animated Appliance & Energy Cards
(skyrotter/ha-appliance-electromenager-cards#1006), which find them there by their translation keys"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import Context, State
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.appliance_autonotify.compat import LINKED_DEVICES
from custom_components.appliance_autonotify.const import DOMAIN
from tests.ha_testing import mock_restore_cache

from .conftest import add_appliance, mock_supernotify, setup_watcher
from .test_vacuum import add_sensor, add_vacuum, setup_vacuum
from .test_watcher import finish_power_cycle, press, set_state, setup_power_watcher

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from tests.ha_testing import MockConfigEntry


def own(hass: HomeAssistant, entry: MockConfigEntry, domain: str, key: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{entry.entry_id}_{key}")
    assert entity_id is not None
    return entity_id


def state(hass: HomeAssistant, entity_id: str) -> str:
    found = hass.states.get(entity_id)
    assert found is not None
    return found.state


async def test_running_and_to_unload_through_a_cycle(hass: HomeAssistant, freezer) -> None:
    calls = mock_supernotify(hass)
    hass.states.async_set("sensor.washer_power", "0", {"unit_of_measurement": "W"})
    entry = await setup_power_watcher(hass, reminder=20)
    running, to_unload = own(hass, entry, "binary_sensor", "running"), own(hass, entry, "switch", "to_unload")
    assert (state(hass, running), state(hass, to_unload)) == (STATE_OFF, STATE_OFF)

    await set_state(hass, "sensor.washer_power", "1800")
    assert state(hass, running) == STATE_ON

    await finish_power_cycle(hass, freezer)
    assert (state(hass, running), state(hass, to_unload)) == (STATE_OFF, STATE_ON)
    told = len(calls)

    # switched off, as by a tap on a card: the same as Finished on a phone, the end notification cleared and no reminder
    switched = Context()
    await hass.services.async_call("switch", "turn_off", {"entity_id": to_unload}, blocking=True, context=switched)
    await hass.async_block_till_done()
    assert state(hass, to_unload) == STATE_OFF
    assert len(calls) == told + 1
    assert calls[-1].data["extra_data"] == {
        "mobile_push_notification_tag": f"appliance_{entry.entry_id}_end",
        "mobile_push_clear_notification": True,
    }
    assert calls[-1].context == switched
    freezer.tick(60 * 60)
    await hass.async_block_till_done()
    assert len(calls) == told + 1


async def test_finished_on_a_phone_switches_to_unload_off(hass: HomeAssistant, freezer) -> None:
    mock_supernotify(hass)
    hass.states.async_set("sensor.washer_power", "0", {"unit_of_measurement": "W"})
    entry = await setup_power_watcher(hass)
    await finish_power_cycle(hass, freezer)
    to_unload = own(hass, entry, "switch", "to_unload")
    assert state(hass, to_unload) == STATE_ON

    await press(hass, f"APPLIANCE_FINISHED_{entry.entry_id}")
    assert state(hass, to_unload) == STATE_OFF


async def test_next_cycle_switches_to_unload_off(hass: HomeAssistant, freezer) -> None:
    """Started again without anyone saying it was seen to, so it was"""
    mock_supernotify(hass)
    hass.states.async_set("sensor.washer_power", "0", {"unit_of_measurement": "W"})
    entry = await setup_power_watcher(hass)
    await finish_power_cycle(hass, freezer)
    to_unload = own(hass, entry, "switch", "to_unload")
    assert state(hass, to_unload) == STATE_ON

    await set_state(hass, "sensor.washer_power", "1800")
    assert state(hass, to_unload) == STATE_OFF


async def test_to_unload_without_an_end_notification(hass: HomeAssistant, freezer) -> None:
    """A card shows it, whether or not the end is notified"""
    mock_supernotify(hass)
    hass.states.async_set("sensor.washer_power", "0", {"unit_of_measurement": "W"})
    entry = await setup_power_watcher(hass, notify_end=False)
    await finish_power_cycle(hass, freezer)
    assert state(hass, own(hass, entry, "switch", "to_unload")) == STATE_ON


async def test_to_unload_switched_on_by_hand(hass: HomeAssistant) -> None:
    calls = mock_supernotify(hass)
    hass.states.async_set("sensor.washer_power", "0", {"unit_of_measurement": "W"})
    entry = await setup_power_watcher(hass)
    to_unload = own(hass, entry, "switch", "to_unload")
    told = len(calls)

    await hass.services.async_call("switch", "turn_on", {"entity_id": to_unload}, blocking=True)
    assert state(hass, to_unload) == STATE_ON
    # with nothing notified
    assert len(calls) == told


async def test_to_unload_kept_through_a_restart(hass: HomeAssistant) -> None:
    """However long it's left, which the cycle itself isn't kept for"""
    mock_supernotify(hass)
    hass.states.async_set("sensor.washer_power", "0", {"unit_of_measurement": "W"})
    mock_restore_cache(hass, [State("switch.washer_to_unload", STATE_ON)])
    entry = await setup_power_watcher(hass)
    to_unload = own(hass, entry, "switch", "to_unload")
    if to_unload != "switch.washer_to_unload":
        pytest.skip("named after no device, before devices were linked")
    assert state(hass, to_unload) == STATE_ON


async def test_integration_appliance_has_no_device_of_its_own(hass: HomeAssistant) -> None:
    """Its entities on the dishwasher's own device, as Home Assistant's helpers put theirs, so a card set up with the
    dishwasher's entities finds them there"""
    appliance = add_appliance(hass)
    entry = await setup_watcher(hass, appliance)

    assert dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id) == []
    entities = er.async_get(hass)
    for domain, key in (("binary_sensor", "running"), ("switch", "to_unload"), ("sensor", "support")):
        entity = entities.async_get(own(hass, entry, domain, key))
        assert entity is not None
        assert (entity.device_id, entity.translation_key) == (appliance.device_id, key)
    assert own(hass, entry, "switch", "to_unload") == "switch.dishwasher_to_unload"


@pytest.mark.skipif(not LINKED_DEVICES, reason="Home Assistant before devices were linked")
async def test_power_monitored_appliance_has_its_entities_on_its_own_device(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.washer_power", "0", {"unit_of_measurement": "W"})
    entry = await setup_power_watcher(hass)
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    entity = er.async_get(hass).async_get(own(hass, entry, "switch", "to_unload"))
    assert entity is not None
    assert entity.device_id == device.id


async def test_own_entities_not_taken_for_the_vacuums(hass: HomeAssistant) -> None:
    """Running, on the vacuum's own device, isn't a running sensor of the vacuum's, as Roborock's Cleaning is, which
    would hold its cleaning open while back on its dock, and Running with it, so it never ended"""
    device_id, _vacuum = add_vacuum(hass)
    add_sensor(hass, device_id, "sensor", "cleaning_area", None, "m²", translation_key="cleaning_area")
    entry = await setup_vacuum(hass, device_id)
    # found afresh as it's set up again, with Running there by then
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert own(hass, entry, "binary_sensor", "running")
    assert "running_sensor" not in entry.runtime_data.capabilities


async def test_to_unload_only_where_there_is_something_to_empty(hass: HomeAssistant) -> None:
    """A washer's, dryer's, washer-dryer's or dishwasher's, never a robot vacuum's or an oven's, and one made for them
    by 1.7.0's betas is removed"""
    device_id, _vacuum = add_vacuum(hass)
    registry = er.async_get(hass)
    oven = add_appliance(hass, "Oven", "NEFF-2", oven=True)
    vacuum_entry = await setup_vacuum(hass, device_id)
    left = registry.async_get_or_create(
        "switch", DOMAIN, f"{vacuum_entry.entry_id}_to_unload", config_entry=vacuum_entry, suggested_object_id="left"
    )
    assert await hass.config_entries.async_reload(vacuum_entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get(left.entity_id) is None
    assert own(hass, vacuum_entry, "binary_sensor", "running")

    oven_entry = await setup_watcher(hass, oven)
    assert registry.async_get_entity_id("switch", DOMAIN, f"{oven_entry.entry_id}_to_unload") is None
    assert own(hass, oven_entry, "binary_sensor", "running")
