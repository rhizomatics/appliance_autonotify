"""Which notification each one takes the place of, where it can, as Supernotify takes from v2.23.0"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from homeassistant.core import HomeAssistant, ServiceCall

from custom_components.appliance_autonotify.const import FAULT_SETTLE
from custom_components.appliance_autonotify.supernotify_api import tracker_available

from .conftest import add_appliance, mock_supernotify, setup_watcher, supernotify_version
from .test_faults import add_faulty
from .test_live_actions import LIVE, mock_live, set_state
from .test_restart import wait
from .test_vacuum import advance, setup_vacuum
from .test_watcher import set_temperature, start_oven

if TYPE_CHECKING:
    from freezegun.api import FrozenDateTimeFactory


async def _cycle(hass: HomeAssistant, live: bool) -> tuple[str, list[ServiceCall]]:
    """A dishwasher's cycle, start to finish, with its start, progress and end notified"""
    appliance = add_appliance(hass)
    notified = mock_supernotify(hass)
    if live:
        mock_live(hass)
    entry = await setup_watcher(hass, appliance, LIVE | {"notify_start": True, "notify_progress": True})
    await set_state(hass, appliance.cycle, "run")
    await set_state(hass, appliance.progress, "50")
    await set_state(hass, appliance.cycle, "finished")
    return f"appliance_{entry.entry_id}", notified


@pytest.mark.parametrize("live", [True, False], ids=["live actions", "pushed"])
@pytest.mark.parametrize("version", ["2.23.0", "2.24.1"])
async def test_one_for_the_cycle(hass: HomeAssistant, version: str, live: bool) -> None:
    supernotify_version(hass, version)
    tag, notified = await _cycle(hass, live)

    everywhere = [c.data for c in notified if c.data.get("delivery_selection") != "fixed"]
    assert everywhere[0]["message"] == "Dishwasher started"
    assert everywhere[-1]["message"] == "Dishwasher is finished"
    assert {d["tracker_id"] for d in everywhere} == {tag}
    assert all(d["extra_data"]["html5_renotify"] is True for d in everywhere)
    # phones still have the end apart from the Live Activity
    assert everywhere[-1]["extra_data"]["mobile_push_notification_tag"] == f"{tag}_end"
    # what's only for phones goes by its tag alone
    phones = [c.data for c in notified if c.data.get("delivery_selection") == "fixed"]
    assert not any("tracker_id" in d or "html5_renotify" in d["extra_data"] for d in phones)


@pytest.mark.parametrize("version", [None, "2.22.9", "2.23.0b1", "main"])
async def test_not_before_2_23(hass: HomeAssistant, version: str | None) -> None:
    """An earlier Supernotify would pass it on to the transports"""
    if version:
        supernotify_version(hass, version)
    _tag, notified = await _cycle(hass, live=True)

    assert notified
    assert not any("tracker_id" in c.data or "html5_renotify" in c.data.get("extra_data", {}) for c in notified)
    assert not tracker_available(hass)


async def test_offline_and_back_apart_from_the_cycle(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    supernotify_version(hass, "2.23.0")
    appliance = add_appliance(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(appliance.cycle, "ready")
    entry = await setup_watcher(hass, appliance, {"offline_after": 30})
    await set_state(hass, appliance.cycle, "unavailable")
    await wait(hass, freezer, 30 * 60)
    await set_state(hass, appliance.cycle, "ready")

    assert [c.data["tracker_id"] for c in calls] == [f"appliance_{entry.entry_id}_offline"] * 2


async def test_fault_by_its_sensor(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    supernotify_version(hass, "2.23.0")
    device_id, _, error = add_faulty(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)
    await set_state(hass, error, "empty_dustbin")
    await advance(hass, freezer, FAULT_SETTLE)

    assert calls[0].data["tracker_id"] == calls[0].data["extra_data"]["mobile_push_notification_tag"]
    assert calls[0].data["tracker_id"].endswith("_vacuum_error")


async def test_up_to_heat_stands_alone(hass: HomeAssistant) -> None:
    """Not replaced by the progress that follows, nor taking the place of the start"""
    supernotify_version(hass, "2.23.0")
    oven, calls, _entry = await start_oven(hass)
    await set_temperature(hass, oven.others["oven_current_cavity_temperature"], "201")

    told = [c.data for c in calls if c.data["message"] == "Oven is pre-heated"]
    assert len(told) == 1
    assert "tracker_id" not in told[0]
    assert "html5_renotify" not in told[0]["extra_data"]
