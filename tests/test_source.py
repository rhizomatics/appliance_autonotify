"""What sent a notification or started a Live Activity, and what it's about, as Supernotify takes from v2.22.0"""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant, ServiceCall

from custom_components.appliance_autonotify.supernotify_api import source_available

from .conftest import add_appliance, mock_supernotify, setup_watcher, supernotify_version
from .test_live_actions import LIVE, mock_live, set_state
from .test_watcher import setup_power_watcher


async def _cycle(hass: HomeAssistant, version: str | None) -> tuple[str, list[ServiceCall], list[ServiceCall]]:
    """A dishwasher's cycle, start to finish, with its start and end notified"""
    if version:
        supernotify_version(hass, version)
    appliance = add_appliance(hass)
    notified = mock_supernotify(hass)
    live = mock_live(hass)
    await setup_watcher(hass, appliance, LIVE | {"notify_start": True})
    await set_state(hass, appliance.cycle, "run")
    await set_state(hass, appliance.progress, "40")
    await set_state(hass, appliance.cycle, "finished")
    return appliance.cycle, notified, live


@pytest.mark.parametrize("version", ["2.22.0", "2.23.1"])
async def test_source_from_2_22(hass: HomeAssistant, version: str) -> None:
    cycle, notified, live = await _cycle(hass, version)

    source = {"integration": "appliance_autonotify", "name": "Dishwasher", "entity_id": cycle}
    assert [c.data["message"] for c in notified] == ["Dishwasher started", "Dishwasher is finished"]
    assert all(c.data["source"] == source for c in notified)
    assert [c.service for c in live] == ["live_start", "live_update", "live_end"]
    assert live[0].data["source"] == source
    # only the start takes a source
    assert not any("source" in c.data for c in live[1:])


@pytest.mark.parametrize("version", [None, "2.21.0", "2.22.0b1", "main"])
async def test_no_source_before_2_22(hass: HomeAssistant, version: str | None) -> None:
    """Not sent where Supernotify can't take it: its `live_start` would refuse it, and its `notify` pass it on to the
    transports, nor where its version can't be compared"""
    _cycle_entity, notified, live = await _cycle(hass, version)

    assert len(notified) == 2
    assert live
    assert not any("source" in c.data for c in [*notified, *live])
    assert not source_available(hass)


async def test_power_monitored_source_is_its_power_sensor(hass: HomeAssistant) -> None:
    supernotify_version(hass, "2.22.0")
    notified = mock_supernotify(hass)
    hass.states.async_set("sensor.washer_power", "0.4", {"unit_of_measurement": "W"})
    await setup_power_watcher(hass, notify_start=True)

    await set_state(hass, "sensor.washer_power", "1800")

    assert notified[0].data["source"] == {
        "integration": "appliance_autonotify",
        "name": "Washer",
        "entity_id": "sensor.washer_power",
    }
