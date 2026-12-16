"""What a robot vacuum or its dock says is wrong, told once it has lasted, docked or not, and cleared once put right"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.appliance_autonotify.const import FAULT_SETTLE, VACUUM_SETTLE
from tests.ha_testing import async_mock_service

from .conftest import mock_supernotify, schema
from .test_restart import restart
from .test_vacuum import add_sensor, add_vacuum, advance, setup_vacuum
from .test_watcher import set_state

if TYPE_CHECKING:
    from freezegun.api import FrozenDateTimeFactory
    from homeassistant.core import ServiceCall


def add_faulty(hass: HomeAssistant) -> tuple[str, str, str]:
    """A vacuum on its dock, with Roborock's sensor of what's wrong with it"""
    device_id, vacuum = add_vacuum(hass)
    error = add_sensor(hass, device_id, "sensor", "vacuum_error", "enum", translation_key="vacuum_error")
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(error, "none")
    return device_id, vacuum, error


def add_dock(hass: HomeAssistant, device_id: str) -> str:
    """Its dock, a device of its own as Roborock has it, with a sensor of what's wrong with that"""
    vacuum = next(e for e in er.async_entries_for_device(er.async_get(hass), device_id) if e.domain == "vacuum")
    source = hass.config_entries.async_get_entry(vacuum.config_entry_id or "")
    assert source is not None
    dock = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("roborock", "Bruno_dock")}, name="Bruno Dock"
    )
    return (
        er
        .async_get(hass)
        .async_get_or_create(
            "sensor", "roborock", "dock_error", device_id=dock.id, config_entry=source, translation_key="dock_error"
        )
        .entity_id
    )


def told(calls: list[ServiceCall]) -> list[tuple[str, str, bool]]:
    """Each message, with its tag, and whether it's only to clear what was told"""
    return [
        (
            call.data["message"],
            call.data["extra_data"].get("mobile_push_notification_tag", "").split("_", 2)[-1],
            call.data["extra_data"].get("mobile_push_clear_notification", False),
        )
        for call in calls
    ]


async def test_fault_told_on_the_dock_and_cleared(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A dustbin that stops it cleaning, reported once docked, with the vacuum itself never in error"""
    device_id, _, error = add_faulty(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)

    await set_state(hass, error, "empty_dustbin")
    await advance(hass, freezer, FAULT_SETTLE - 1)
    assert calls == []
    await advance(hass, freezer, 1)
    assert told(calls) == [("Bruno: empty_dustbin", "vacuum_error", False)]
    # the once, however long it lasts, and whatever the connection does
    await set_state(hass, error, "unavailable")
    await set_state(hass, error, "empty_dustbin")
    await advance(hass, freezer, 86400)
    assert len(calls) == 1

    await set_state(hass, error, "none")
    assert told(calls)[1:] == [("Bruno", "vacuum_error", True)]
    assert calls[1].data["delivery_selection"] == "fixed"
    # and told again if it comes back
    await set_state(hass, error, "empty_dustbin")
    await advance(hass, freezer, FAULT_SETTLE)
    assert len(calls) == 3


async def test_passing_fault_is_not_told(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """As a real vacuum reports a past one again on reconnecting, for four minutes"""
    device_id, _, error = add_faulty(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)
    await set_state(hass, error, "robot_trapped")
    await advance(hass, freezer, 240)
    await set_state(hass, error, "none")
    await advance(hass, freezer, 3600)
    assert calls == []


async def test_another_fault_takes_its_place(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    device_id, _, error = add_faulty(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)
    await set_state(hass, error, "no_dustbin")
    await advance(hass, freezer, 200)
    # a wait of its own
    await set_state(hass, error, "filter_blocked")
    await advance(hass, freezer, 200)
    assert calls == []
    await advance(hass, freezer, 100)
    await set_state(hass, error, "no_dustbin")
    await advance(hass, freezer, FAULT_SETTLE)
    assert told(calls) == [
        ("Bruno: filter_blocked", "vacuum_error", False),
        ("Bruno: no_dustbin", "vacuum_error", False),
    ]


@pytest.mark.parametrize("state", ["low_battery", "ok", "unknown", "unavailable"])
async def test_nothing_to_do_is_not_told(hass: HomeAssistant, freezer: FrozenDateTimeFactory, state: str) -> None:
    device_id, _, error = add_faulty(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)
    await set_state(hass, error, state)
    await advance(hass, freezer, 3600)
    assert calls == []


async def test_unavailable_as_it_falls_due(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Told once it can be heard from again, if it's still there"""
    device_id, _, error = add_faulty(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)
    await set_state(hass, error, "no_dustbin")
    await set_state(hass, error, "unavailable")
    await advance(hass, freezer, FAULT_SETTLE)
    assert calls == []
    await set_state(hass, error, "no_dustbin")
    await advance(hass, freezer, FAULT_SETTLE)
    assert len(calls) == 1


async def test_dock_has_its_own(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    device_id, _, error = add_faulty(hass)
    dock = add_dock(hass, device_id)
    hass.states.async_set(dock, "ok")
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)
    await set_state(hass, dock, "waste_water_tank_full")
    await set_state(hass, error, "no_dustbin")
    await advance(hass, freezer, FAULT_SETTLE)
    assert sorted(told(calls)) == [
        ("Bruno: no_dustbin", "vacuum_error", False),
        ("Bruno: waste_water_tank_full", "dock_error", False),
    ]
    await set_state(hass, dock, "ok")
    assert told(calls)[2:] == [("Bruno", "dock_error", True)]


async def test_stuck_says_what_is_wrong(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """In place of the fault already told, so there's the one notification"""
    device_id, vacuum, error = add_faulty(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id, notify_start=True)
    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, error, "robot_trapped")
    await set_state(hass, vacuum, "error")
    await advance(hass, freezer, FAULT_SETTLE)
    assert told(calls)[-1] == ("Bruno: robot_trapped", "vacuum_error", False)
    await advance(hass, freezer, VACUUM_SETTLE - FAULT_SETTLE)
    assert told(calls)[-1] == ("Bruno needs help: robot_trapped", "vacuum_error", False)
    await set_state(hass, error, "none")
    assert told(calls)[-1] == ("Bruno", "vacuum_error", True)


async def test_kept_through_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Not told again, and cleared if put right while Home Assistant was off, however many restarts later"""
    device_id, _, error = add_faulty(hass)
    calls = mock_supernotify(hass)
    entry = await setup_vacuum(hass, device_id)
    await set_state(hass, error, "no_dustbin")
    await advance(hass, freezer, FAULT_SETTLE)
    for _ in range(2):
        await restart(hass, entry, freezer, off_for=60)
        await advance(hass, freezer, 3600)
    assert len(calls) == 1
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.states.async_set(error, "none")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert told(calls)[1:] == [("Bruno", "vacuum_error", True)]


async def test_switched_off(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    device_id, vacuum, error = add_faulty(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id, notify_fault=False)
    await set_state(hass, vacuum, "cleaning")
    sent = len(calls)
    await set_state(hass, error, "robot_trapped")
    await set_state(hass, vacuum, "error")
    await advance(hass, freezer, VACUUM_SETTLE)
    # still told that it's stuck, as before
    assert [call.data["message"] for call in calls[sent:]][-1] == "Bruno needs help"
    assert not any("robot_trapped" in call.data["message"] for call in calls)


async def test_without_supernotify(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    device_id, _, error = add_faulty(hass)
    await setup_vacuum(hass, device_id, targets=["notify.kitchen"])
    calls = async_mock_service(hass, "notify", "send_message")
    await set_state(hass, error, "no_dustbin")
    await advance(hass, freezer, FAULT_SETTLE)
    await set_state(hass, error, "none")
    assert [call.data["message"] for call in calls] == ["Bruno: no_dustbin"]


async def test_setting_only_where_there_are_faults(hass: HomeAssistant) -> None:
    mock_supernotify(hass)
    device_id, _, _ = add_faulty(hass)
    entry = await setup_vacuum(hass, device_id)
    fields = {str(k): k for k in schema(await hass.config_entries.options.async_init(entry.entry_id))}
    assert fields["notify_fault"].default() is True
    other_id, vacuum = add_vacuum(hass, "Upstairs", "ecovacs")
    hass.states.async_set(vacuum, "docked")
    other = await setup_vacuum(hass, other_id)
    assert "notify_fault" not in {str(k) for k in schema(await hass.config_entries.options.async_init(other.entry_id))}


def add_narwal(hass: HomeAssistant) -> tuple[str, str, dict[str, str]]:
    """A Narwal Freo 20 through narwal 1.0.12, as in #107, with problem binary sensors of an error, of maintenance
    required and of parts to replace, and no sensor saying what's wrong"""
    device_id, vacuum = add_vacuum(hass, platform="narwal")
    problems = {
        key: add_sensor(hass, device_id, "binary_sensor", key, "problem", translation_key=key)
        for key in ("error", "maintenance_required", "replacement_required")
    }
    hass.states.async_set(vacuum, "docked")
    for key, entity_id in problems.items():
        hass.states.async_set(entity_id, "off", {"friendly_name": f"Bruno {key.replace('_', ' ').capitalize()}"})
    return device_id, vacuum, problems


async def test_problem_sensor_of_an_error_is_a_fault(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The Narwal's Error, on once it has lasted, told by its name since it can't say what's wrong, and cleared once
    it's off, while its maintenance and replacement sensors, which have reminders of their own, are no faults (#123)"""
    device_id, _, problems = add_narwal(hass)
    calls = mock_supernotify(hass)
    entry = await setup_vacuum(hass, device_id)
    assert entry.runtime_data.fault_ids == {"error": problems["error"]}
    assert "faults" in entry.runtime_data.capabilities

    await set_state(hass, problems["maintenance_required"], "on")
    # as Home Assistant has it, with its name in the vacuum's language
    hass.states.async_set(problems["error"], "on", {"friendly_name": "Bruno Error"})
    await hass.async_block_till_done()
    await advance(hass, freezer, FAULT_SETTLE - 1)
    assert calls == []
    await advance(hass, freezer, 1)
    assert told(calls) == [("Bruno: Error", "error", False)]

    await set_state(hass, problems["error"], "off")
    assert told(calls)[1:] == [("Bruno", "error", True)]


async def test_problem_sensor_on_for_a_moment_is_not_told(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """As the Narwal in #107, in error for five seconds before carrying on"""
    device_id, _, problems = add_narwal(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)

    await set_state(hass, problems["error"], "on")
    await advance(hass, freezer, 5)
    await set_state(hass, problems["error"], "off")
    await advance(hass, freezer, FAULT_SETTLE)
    assert calls == []


async def test_problem_sensor_of_the_dock_is_not_a_fault(hass: HomeAssistant) -> None:
    """Roborock's Water shortage, of its dock's own state, alongside its Dock error, isn't one"""
    device_id, _, error = add_faulty(hass)
    add_sensor(hass, device_id, "binary_sensor", "water_shortage", "problem", translation_key="water_shortage")
    mock_supernotify(hass)
    entry = await setup_vacuum(hass, device_id)
    assert entry.runtime_data.fault_ids == {"vacuum_error": error}
