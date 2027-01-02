from __future__ import annotations

from datetime import timedelta
from itertools import pairwise
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from custom_components.appliance_autonotify.const import (
    BETA_LABEL,
    DOMAIN,
    LIVE_SETTLE,
    VACUUM_BLIP_SETTLE,
    VACUUM_COMPLETE_SETTLE,
    VACUUM_ERROR_SETTLE,
    VACUUM_HELD_SETTLE,
    VACUUM_MIDWAY_SETTLE,
    VACUUM_SETTLE,
)
from custom_components.appliance_autonotify.diagnostics import async_get_config_entry_diagnostics
from custom_components.appliance_autonotify.discovery import appliance_beta
from tests.ha_testing import MockConfigEntry, async_fire_time_changed, async_mock_service

from .conftest import mock_supernotify, placeholders, schema
from .test_watcher import ANDROID, ended, pass_time, set_state

if TYPE_CHECKING:
    from freezegun.api import FrozenDateTimeFactory

ICON = "mdi:robot-vacuum"


def add_vacuum(hass: HomeAssistant, name: str = "Bruno", platform: str = "roborock") -> tuple[str, str]:
    """Register a robot vacuum as any vendor integration would, returning its device and vacuum entity"""
    source = MockConfigEntry(domain=platform)
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={(platform, name)}, name=name
    )
    entity = er.async_get(hass).async_get_or_create(
        "vacuum", platform, name, suggested_object_id=name.lower(), device_id=device.id, config_entry=source
    )
    return device.id, entity.entity_id


def add_percentage(hass: HomeAssistant, device_id: str, key: str, device_class: str | None = None) -> str:
    """A sensor of the vacuum's in %, as its integration would have it, returning its entity"""
    return add_sensor(hass, device_id, "sensor", key, device_class, "%")


def add_running(hass: HomeAssistant, device_id: str, key: str) -> str:
    """A running binary sensor of the vacuum's, as Roborock's Cleaning or its mop drying, returning its entity"""
    return add_sensor(hass, device_id, "binary_sensor", key, "running")


def add_sensor(
    hass: HomeAssistant,
    device_id: str,
    domain: str,
    key: str,
    device_class: str | None,
    unit: str | None = None,
    translation_key: str | None = None,
) -> str:
    vacuum = next(e for e in er.async_entries_for_device(er.async_get(hass), device_id) if e.domain == "vacuum")
    source = hass.config_entries.async_get_entry(vacuum.config_entry_id or "")
    assert source is not None
    entity = er.async_get(hass).async_get_or_create(
        domain,
        source.domain,
        f"{device_id}_{key}",
        suggested_object_id=f"bruno_{key}",
        device_id=device_id,
        config_entry=source,
        unit_of_measurement=unit,
        original_device_class=device_class,
        translation_key=translation_key,
    )
    return entity.entity_id


async def setup_vacuum(hass: HomeAssistant, device_id: str, **options: object) -> MockConfigEntry:
    assert await async_setup_component(hass, "notify", {})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Bruno",
        unique_id=device_id,
        data={"device_id": device_id, "type": "vacuum"},
        options=options,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_vacuum_is_set_up_automatically(hass: HomeAssistant) -> None:
    device_id, _ = add_vacuum(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert placeholders(result)["found"] == "Appliances found:\n\n- Bruno"
    await hass.config_entries.flow.async_configure(result["flow_id"], {"auto_discover": True})
    await hass.async_block_till_done()

    entry = hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, device_id)
    assert entry is not None
    assert entry.data == {
        "device_id": device_id,
        "type": "vacuum",
        "dashboard_found": True,
        "title": "Bruno - roborock",
    }
    assert entry.state is ConfigEntryState.LOADED

    # and one added later is set up as it appears
    other_id, _ = add_vacuum(hass, "Upstairs", "ecovacs")
    await hass.async_block_till_done()
    other = hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, other_id)
    assert other is not None
    assert other.data == {
        "device_id": other_id,
        "type": "vacuum",
        "dashboard_found": True,
        "title": "Upstairs - ecovacs",
    }


async def test_vacuum_offered_keeps_its_type(hass: HomeAssistant) -> None:
    device_id, _ = add_vacuum(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    await hass.config_entries.flow.async_configure(result["flow_id"], {"auto_discover": False})
    await hass.async_block_till_done()
    flow = next(
        f for f in hass.config_entries.flow.async_progress_by_handler(DOMAIN) if f["context"]["unique_id"] == device_id
    )
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    assert result["data"] == {"device_id": device_id, "type": "vacuum"}


def told(calls: list[ServiceCall]) -> list[ServiceCall]:
    """What was notified, leaving out the quiet updates of the Live Activity as the vacuum pauses or heads back"""
    told: list[ServiceCall] = []
    after_state = False
    for call in calls:
        quiet = bool(call.data.get("extra_data", {}).get("silent"))
        state = quiet and call.data["message"] in ("paused", "returning")
        # carrying on after one is told of quietly too
        if not state and not (quiet and after_state):
            told.append(call)
        after_state = state
    return told


async def test_vacuum_cleaning_is_a_cycle(hass: HomeAssistant) -> None:
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id, notify_start=True)
    tag = f"appliance_{entry.entry_id}"

    await set_state(hass, vacuum, "cleaning")
    assert len(told(calls)) == 1
    assert calls[0].data == {
        "message": "Bruno started",
        "title": "Bruno",
        "force_resend": True,
        "extra_data": {"mobile_push_notification_tag": tag, "live_update": True, "notification_icon": ICON, **ANDROID},
    }

    # paused, on its way back, or away with the vendor cloud, it's still the same cleaning
    for state in ("paused", "cleaning", "returning", "unavailable"):
        await set_state(hass, vacuum, state)
    assert len(told(calls)) == 1

    # back, but not over till it has stayed back
    await set_state(hass, vacuum, "docked")
    assert len(told(calls)) == 1
    await pass_time(hass, VACUUM_SETTLE)
    assert len(told(calls)) == 3
    # the Live Activity told quietly as it paused, carried on and headed back
    assert [call.data["message"] for call in calls[1:4]] == ["paused", "Bruno started", "returning"]
    assert told(calls)[1].data["extra_data"] == {
        "mobile_push_notification_tag": tag,
        "mobile_push_clear_notification": True,
    }
    assert told(calls)[2].data == ended("Bruno", entry.entry_id, ICON, force_resend=True)

    # docked again is no new end
    await set_state(hass, vacuum, "idle")
    assert len(told(calls)) == 3


async def test_vacuum_stuck_is_told(hass: HomeAssistant) -> None:
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    # already cleaning when Home Assistant starts
    hass.states.async_set(vacuum, "cleaning")
    entry = await setup_vacuum(hass, device_id)
    tag = f"appliance_{entry.entry_id}"

    await set_state(hass, vacuum, "error")
    assert calls == []
    # stuck once it has stayed so, the Live Activity closed, with no end since it didn't finish, and a call for help
    await pass_time(hass, VACUUM_SETTLE)
    assert len(calls) == 2
    assert calls[0].data["extra_data"] == {"mobile_push_notification_tag": tag, "mobile_push_clear_notification": True}
    assert calls[1].data == {
        "message": "Bruno needs help",
        "title": "Bruno",
        "force_resend": True,
        "extra_data": {"notification_icon": ICON},
    }

    # once seen to and docked, nothing more to tell
    await set_state(hass, vacuum, "docked")
    assert len(calls) == 2


async def test_vacuum_without_supernotify(hass: HomeAssistant) -> None:
    device_id, vacuum = add_vacuum(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, targets=["notify.phone"])
    calls = async_mock_service(hass, "notify", "send_message")
    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, vacuum, "error")
    await pass_time(hass, VACUUM_SETTLE)
    assert [call.data["message"] for call in calls] == ["Bruno needs help"]


async def test_vacuum_gone_is_retried(hass: HomeAssistant) -> None:
    device_id, vacuum = add_vacuum(hass)
    er.async_get(hass).async_remove(vacuum)
    entry = MockConfigEntry(domain=DOMAIN, title="Bruno", data={"device_id": device_id, "type": "vacuum"})
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def advance(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float) -> None:
    """Time passing, on the clock the states are stamped with as well as for the timers"""
    freezer.tick(seconds)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_vacuum_back_to_wash_its_mop_is_the_same_cleaning(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, notify_start=True)

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE - 60)
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert len(told(calls)) == 1

    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert len(told(calls)) == 3


async def test_vacuum_docked_as_it_sets_off_is_the_same_cleaning(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A real Ecovacs cleaning, washing its mop after each room, which its integration reports docked within a second
    of most times it sets off, and keeps to while it cleans the room, until it's back for the next wash"""
    freezer.move_to("2026-10-15T12:46:00+00:00")
    device_id, vacuum = add_vacuum(hass, platform="ecovacs")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, notify_start=True)

    # seconds from one activity to the next, as reported from 14:46:53 to 15:59:30
    for state, seconds in (
        ("cleaning", 0.6),
        ("docked", 1161),  # out cleaning for 19 minutes, said to be docked, and back for its mop till 15:06:15
        ("cleaning", 1123),
        ("docked", 117),  # back for its mop
        ("cleaning", 0.8),
        ("docked", 290),
        ("cleaning", 0.6),
        ("docked", 339),
        ("cleaning", 1051),
        ("docked", 110),
        ("cleaning", 119),
        ("returning", 44),
    ):
        await set_state(hass, vacuum, state)
        await advance(hass, freezer, seconds)
    assert [call.data["message"] for call in told(calls)] == ["Bruno started"]

    # back for good, and over once it has stayed so
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE - 1)
    assert len(told(calls)) == 1
    await advance(hass, freezer, 1)
    assert [call.data["message"] for call in told(calls)] == ["Bruno started", "Bruno is finished", "Bruno is finished"]


async def test_vacuum_long_on_its_dock_part_way_through(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A real Ecovacs cleaning, back on its dock straight from cleaning for twelve minutes part way through, as it was
    from 10:59:32 to 11:11:47, which is the same cleaning, not one ending and another starting"""
    freezer.move_to("2026-10-17T08:21:00+00:00")
    device_id, vacuum = add_vacuum(hass, platform="ecovacs")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, notify_start=True, returns_partway=True)

    # seconds from one activity to the next, as reported from 10:21:32 to 11:26:08
    for state, seconds in (
        ("cleaning", 1115),
        ("docked", 111),  # back for its mop
        ("cleaning", 1054),
        ("docked", 735),  # on its dock for over ten minutes
        ("cleaning", 819),
        ("returning", 42),
    ):
        await set_state(hass, vacuum, state)
        await advance(hass, freezer, seconds)
    assert [call.data["message"] for call in told(calls)] == ["Bruno started"]

    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert [call.data["message"] for call in told(calls)] == ["Bruno started", "Bruno is finished", "Bruno is finished"]


async def test_vacuum_straight_back_from_cleaning_for_good(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """One that never says it's on its way back is over once it has stayed on its dock long enough not to set off again"""
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, returns_partway=True)

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1200)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    # a second docked, or idle, doesn't make it any sooner
    await set_state(hass, vacuum, "idle")
    await advance(hass, freezer, VACUUM_MIDWAY_SETTLE - VACUUM_SETTLE - 1)
    assert len(calls) == 1
    await advance(hass, freezer, 1)
    assert [call.data["message"] for call in calls] == ["Bruno started", "Bruno is finished", "Bruno is finished"]


async def test_vacuum_paused_on_its_dock_once_back(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A real Ecovacs, said to be paused two minutes after it was back on its dock, as it was at 22:53:39, then away
    with the vendor cloud for the night, which is still the end of its cleaning"""
    device_id, vacuum = add_vacuum(hass, platform="ecovacs")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id)

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1200)
    await set_state(hass, vacuum, "returning")
    await advance(hass, freezer, 36)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, 116)
    await set_state(hass, vacuum, "paused")
    await advance(hass, freezer, 60)
    await set_state(hass, vacuum, "unavailable")
    await advance(hass, freezer, VACUUM_SETTLE - 176)
    assert [call.data["message"] for call in told(calls)] == ["Bruno started", "Bruno is finished", "Bruno is finished"]

    # nor is it a new cleaning when it's back from the cloud
    for state in ("paused", "docked"):
        await set_state(hass, vacuum, state)
    assert len(told(calls)) == 3


async def test_vacuum_paused_out_cleaning(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Paused while it's out, even if its integration said it was docked as it set off, is still the same cleaning"""
    device_id, vacuum = add_vacuum(hass, platform="ecovacs")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id)

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, 600)
    await set_state(hass, vacuum, "paused")
    await advance(hass, freezer, VACUUM_BLIP_SETTLE)
    assert len(told(calls)) == 1


async def test_vacuum_cleaning_through_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Home Assistant restarted part way through a cleaning, while the integration reports a past error again, as on
    17/10 at 15:17: what it says next shows it was cleaning, so its end is still told, with no second start"""
    device_id, vacuum = add_vacuum(hass, platform="ecovacs")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "error")
    await setup_vacuum(hass, device_id, notify_start=True)

    await advance(hass, freezer, 557)
    await set_state(hass, vacuum, "returning")
    await advance(hass, freezer, 44)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert [call.data["message"] for call in calls] == ["Bruno is finished", "Bruno is finished"]


async def test_vacuum_docked_through_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Restarted with nothing to go by, then docked: no cleaning to tell of, and the next one starts as usual"""
    device_id, vacuum = add_vacuum(hass, platform="ecovacs")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "unknown")
    await setup_vacuum(hass, device_id, notify_start=True)

    for state in ("docked", "error", "docked"):
        await set_state(hass, vacuum, state)
    await advance(hass, freezer, VACUUM_MIDWAY_SETTLE)
    assert calls == []

    await set_state(hass, vacuum, "cleaning")
    assert [call.data["message"] for call in calls] == ["Bruno started"]


async def test_vacuum_docked_as_it_sets_off_and_never_heard_from_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Stopped as soon as it set off, which the integration reports just as it would one leaving its dock"""
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id)

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert len(calls) == 1
    await advance(hass, freezer, VACUUM_BLIP_SETTLE)
    assert [call.data["message"] for call in calls] == ["Bruno started", "Bruno is finished", "Bruno is finished"]


async def test_vacuum_as_a_real_one_reports_it(hass: HomeAssistant) -> None:
    """The activities of a real vacuum, docked with an error, washing its mop, then out for a short cleaning that it
    reports docked for two minutes as it sets off"""
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "unknown")
    await setup_vacuum(hass, device_id, notify_start=True)

    for state in ("docked", "error", "docked", "paused", "docked", "paused", "docked"):
        await set_state(hass, vacuum, state)
    assert told(calls) == []

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, vacuum, "docked")
    await pass_time(hass, 128)
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    assert len(told(calls)) == 1
    await pass_time(hass, VACUUM_SETTLE)
    assert len(told(calls)) == 3
    assert calls[2].data["message"] == "Bruno is finished"


async def test_vacuum_error_once_back_is_the_end(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "cleaning")
    await setup_vacuum(hass, device_id)

    await advance(hass, freezer, 1200)
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    # an empty water tank, say, which the vacuum's own app tells of
    await set_state(hass, vacuum, "error")
    await pass_time(hass, VACUUM_SETTLE)
    assert len(told(calls)) == 2
    assert told(calls)[1].data["message"] == "Bruno is finished"


async def test_vacuum_error_again_on_reconnecting_isnt_stuck(hass: HomeAssistant) -> None:
    """A real vacuum whose integration, on reconnecting part way through, reports a past error for four minutes while
    the vacuum carries on, washing its mop twice before"""
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, notify_start=True)

    await set_state(hass, vacuum, "cleaning")
    for _ in range(2):
        await set_state(hass, vacuum, "docked")
        await pass_time(hass, 180)
        await set_state(hass, vacuum, "cleaning")
    for state in ("unknown", "cleaning", "error"):
        await set_state(hass, vacuum, state)
    await pass_time(hass, 240)
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    assert len(told(calls)) == 1
    await pass_time(hass, VACUUM_SETTLE)
    assert len(told(calls)) == 3
    assert calls[2].data["message"] == "Bruno is finished"
    assert "Bruno needs help" not in [call.data["message"] for call in told(calls)]


async def test_vacuum_stuck_in_italian(hass: HomeAssistant) -> None:
    hass.config.language = "it"
    device_id, vacuum = add_vacuum(hass)
    hass.states.async_set(vacuum, "cleaning")
    await setup_vacuum(hass, device_id, targets=["notify.phone"])
    calls = async_mock_service(hass, "notify", "send_message")
    await set_state(hass, vacuum, "error")
    await pass_time(hass, VACUUM_SETTLE)
    assert [call.data["message"] for call in calls] == ["Bruno ha bisogno di aiuto"]


async def test_vacuum_done_by_its_own_progress_ends_soon(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A real Roborock cleaning on 21/10, its progress going to 100 as it set off back at 08:20:20, docked at 08:23:26,
    over 30 seconds later rather than 10 minutes, while its battery reaching 100 and a brush's life left at 100 don't
    count"""
    device_id, vacuum = add_vacuum(hass)
    progress = add_percentage(hass, device_id, "cleaning_progress")
    battery = add_percentage(hass, device_id, "battery", "battery")
    brush = add_percentage(hass, device_id, "brush_left")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    # as left by the cleaning before
    hass.states.async_set(progress, "100")
    hass.states.async_set(brush, "100")
    hass.states.async_set(battery, "99")
    await setup_vacuum(hass, device_id, notify_start=True)

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 16)
    await set_state(hass, progress, "0")
    await set_state(hass, battery, "100")
    await advance(hass, freezer, 3000)
    await set_state(hass, progress, "77")
    await set_state(hass, progress, "100")
    await advance(hass, freezer, 3)
    await set_state(hass, vacuum, "returning")
    await advance(hass, freezer, 183)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_COMPLETE_SETTLE - 1)
    assert len(told(calls)) == 1
    await advance(hass, freezer, 1)
    assert [call.data["message"] for call in told(calls)] == ["Bruno started", "Bruno is finished", "Bruno is finished"]

    # the next cleaning starts from the 100 left by this one, which isn't its end
    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE - 1)
    assert len(told(calls)) == 4
    await advance(hass, freezer, 1)
    assert len(told(calls)) == 6


async def test_vacuum_back_to_wash_its_mop_short_of_100(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Back on its dock to wash its mop, as Roborock reports it, with its progress not yet at 100, is the same
    cleaning"""
    device_id, vacuum = add_vacuum(hass)
    progress = add_percentage(hass, device_id, "cleaning_progress")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(progress, "100")
    await setup_vacuum(hass, device_id)

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, progress, "40")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE - 60)
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert len(told(calls)) == 1


async def test_vacuum_progress_at_100_once_back(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Progress that only reaches 100 once the vacuum is back on its dock ends the cleaning as soon"""
    device_id, vacuum = add_vacuum(hass)
    progress = add_percentage(hass, device_id, "cleaning_progress")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id)

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, progress, "90")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, 60)
    await set_state(hass, progress, "100")
    await advance(hass, freezer, VACUUM_COMPLETE_SETTLE)
    assert len(told(calls)) == 3


async def test_vacuum_wait_on_its_dock_is_a_setting(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)

    # offered with the end, as it comes and so not kept
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["data_schema"] is not None
    end = next(v for k, v in schema(result).items() if k == "end")
    assert next(k for k in end.schema.schema if k == "grace_period").default() == VACUUM_SETTLE
    form: dict[str, dict[str, object]] = {"start": {}, "notify": {}}
    await hass.config_entries.options.async_configure(
        result["flow_id"], form | {"end": {"grace_period": VACUUM_SETTLE}}
    )
    await hass.async_block_till_done()
    assert entry.options == {}

    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], form | {"end": {"grace_period": 120}})
    await hass.async_block_till_done()
    assert entry.options == {"grace_period": 120}

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, 119)
    assert len(told(calls)) == 1
    await advance(hass, freezer, 1)
    assert len(told(calls)) == 3


async def test_vacuum_recharging_part_way_through(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A Roborock S6 as Vacuum Agent recorded it, its Cleaning on through a recharge at 19% and the cleaning carried on
    after, going off only at the end, which is then over soon after it's back, while its mop drying coming on once it's
    back holds nothing open"""
    device_id, vacuum = add_vacuum(hass)
    cleaning = add_running(hass, device_id, "cleaning")
    drying = add_running(hass, device_id, "mop_drying")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(cleaning, "off")
    hass.states.async_set(drying, "off")
    await setup_vacuum(hass, device_id, notify_start=True)

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, cleaning, "on")
    await advance(hass, freezer, 3600)
    await set_state(hass, vacuum, "returning")
    await advance(hass, freezer, 60)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, 2 * 3600)
    assert len(told(calls)) == 1
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1800)
    await set_state(hass, vacuum, "returning")
    await advance(hass, freezer, 60)
    await set_state(hass, vacuum, "docked")
    await set_state(hass, drying, "on")
    await advance(hass, freezer, 10)
    await set_state(hass, cleaning, "off")
    await advance(hass, freezer, VACUUM_COMPLETE_SETTLE - 1)
    assert len(told(calls)) == 1
    await advance(hass, freezer, 1)
    assert [call.data["message"] for call in told(calls)] == ["Bruno started", "Bruno is finished", "Bruno is finished"]


async def test_vacuum_running_sensor_off_before_its_back(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    device_id, vacuum = add_vacuum(hass)
    cleaning = add_running(hass, device_id, "cleaning")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(cleaning, "off")
    await setup_vacuum(hass, device_id)

    # on just before the vacuum says it's cleaning, as one tick of its integration can have it
    await set_state(hass, cleaning, "on")
    await advance(hass, freezer, 1)
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1200)
    await set_state(hass, cleaning, "off")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_COMPLETE_SETTLE)
    assert len(told(calls)) == 3


async def test_vacuum_running_sensor_stuck_on(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A running sensor that never goes off holds the cleaning open only so long"""
    device_id, vacuum = add_vacuum(hass)
    cleaning = add_running(hass, device_id, "cleaning")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(cleaning, "off")
    await setup_vacuum(hass, device_id)

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, cleaning, "on")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    # paused on its dock is still waiting on it
    await set_state(hass, vacuum, "paused")
    await advance(hass, freezer, VACUUM_HELD_SETTLE - 1)
    assert len(told(calls)) == 1
    await advance(hass, freezer, 1)
    assert len(told(calls)) == 3


async def test_vacuum_running_sensor_on_from_before(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Its mop still drying from the cleaning before as it sets off, or coming on later, isn't its cleaning"""
    device_id, vacuum = add_vacuum(hass)
    drying = add_running(hass, device_id, "mop_drying")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(drying, "on")
    await setup_vacuum(hass, device_id)
    await advance(hass, freezer, 3600)

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert len(told(calls)) == 3

    await set_state(hass, drying, "off")
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 600)
    await set_state(hass, drying, "on")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert len(told(calls)) == 6


async def test_vacuum_running_sensor_through_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Cleaning as Home Assistant starts, its running sensor on, still holds the cleaning open"""
    device_id, vacuum = add_vacuum(hass)
    cleaning = add_running(hass, device_id, "cleaning")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "cleaning")
    hass.states.async_set(cleaning, "on")
    await setup_vacuum(hass, device_id)

    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert told(calls) == []
    await set_state(hass, cleaning, "off")
    await advance(hass, freezer, VACUUM_COMPLETE_SETTLE)
    assert len(told(calls)) == 2


async def test_vacuum_status_is_said_as_it_goes(hass: HomeAssistant) -> None:
    """What Roborock's Status says it's doing, sweeping or relocating, is what its Live Activity says, as a stage"""
    device_id, vacuum = add_vacuum(hass)
    status = add_sensor(hass, device_id, "sensor", "status", "enum", translation_key="status")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(status, "charging")
    entry = await setup_vacuum(hass, device_id)
    tag = f"appliance_{entry.entry_id}"

    # docked, what it's doing is nothing to tell
    await set_state(hass, status, "sweeping")
    assert calls == []

    # already sweeping as it's said to be cleaning, so told straight after the start
    await set_state(hass, vacuum, "cleaning")
    assert [c.data["message"] for c in calls] == ["Bruno started", "sweeping"]
    assert calls[1].data["title"] == "Bruno"
    assert calls[1].data["force_resend"] is True
    assert calls[1].data["extra_data"] == {
        "mobile_push_notification_tag": tag,
        "live_update": True,
        "notification_icon": ICON,
        **ANDROID,
        "silent": True,
        "alert_once": True,
    }

    # and again as it goes, back to sweeping after relocating, with nothing said while it can't be heard from
    for state in ("relocating", "unavailable", "sweeping"):
        await set_state(hass, status, state)
    assert [c.data["message"] for c in calls[2:]] == ["relocating", "sweeping"]

    # once its cleaning is over, nothing more
    await set_state(hass, vacuum, "docked")
    await set_state(hass, status, "charging")
    await pass_time(hass, VACUUM_SETTLE)
    count = len(calls)
    await set_state(hass, status, "idle")
    assert len(calls) == count


def add_roborock(hass: HomeAssistant) -> tuple[str, str, str, str, str]:
    """A vacuum with Roborock's Status, Cleaning mode and Cleaning progress, returning its device and those entities"""
    device_id, vacuum = add_vacuum(hass)
    status = add_sensor(hass, device_id, "sensor", "status", "enum", translation_key="status")
    mode = add_sensor(hass, device_id, "select", "cleaning_mode", None, translation_key="cleaning_mode")
    progress = add_sensor(hass, device_id, "sensor", "cleaning_progress", None, "%", translation_key="clean_percent")
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(status, "charging")
    hass.states.async_set(mode, "vac_and_mop")
    # as left by the cleaning before
    hass.states.async_set(progress, "100")
    return device_id, vacuum, status, mode, progress


async def test_vacuum_shows_its_cleaning_mode_status_and_progress(hass: HomeAssistant) -> None:
    """Its cleaning mode is its program, said with its status unless chosen otherwise, under its name alone, with its
    own progress on the bar once that's no longer what the cleaning before left"""
    device_id, vacuum, status, _, progress = add_roborock(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)

    await set_state(hass, status, "sweeping")
    await set_state(hass, vacuum, "cleaning")
    assert [(c.data["title"], c.data["message"]) for c in calls] == [
        ("Bruno", "Bruno started"),
        ("Bruno", "vac_and_mop · sweeping"),
    ]
    # the 100 left from before is no progress of this cleaning
    assert all("progress" not in c.data["extra_data"] for c in calls)

    await set_state(hass, progress, "0")
    assert calls[-1].data["message"] == "vac_and_mop · sweeping"
    assert (calls[-1].data["extra_data"]["progress"], calls[-1].data["extra_data"]["critical_text"]) == (0, "0%")
    await set_state(hass, progress, "3")
    assert len(calls) == 4
    await set_state(hass, progress, "5")
    assert len(calls) == 5
    await set_state(hass, status, "relocating")
    assert (calls[-1].data["message"], calls[-1].data["extra_data"]["progress"]) == ("vac_and_mop · relocating", 5)


@pytest.mark.parametrize(("back_at", "complete"), [(100, True), (87, False)])
async def test_vacuum_progress_back_from_unavailable_on_its_way_home(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, back_at: int, complete: bool
) -> None:
    """Progress going unavailable as the vacuum heads back, with its cloud connection, and coming back at 100, which
    left a Roborock's Live Activity at 51% all the way home on 22/11. Its progress is shown as it comes back, 100 or
    short of it where it couldn't get everywhere, and a 100 still ends the cleaning soon after it's back"""
    device_id, vacuum, status, _, progress = add_roborock(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)

    await set_state(hass, status, "sweeping")
    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, progress, "0")
    await set_state(hass, progress, "51")
    await set_state(hass, status, "returning_home")
    await set_state(hass, vacuum, "returning")
    assert (calls[-1].data["message"], calls[-1].data["extra_data"]["progress"]) == ("vac_and_mop · returning_home", 51)

    await set_state(hass, progress, "unavailable")
    await set_state(hass, progress, str(back_at))
    assert (calls[-1].data["message"], calls[-1].data["extra_data"]["progress"]) == (
        "vac_and_mop · returning_home",
        back_at,
    )

    count = len(calls)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_COMPLETE_SETTLE)
    assert len(calls) > count if complete else len(calls) == count
    await advance(hass, freezer, VACUUM_SETTLE)
    assert calls[-1].data["message"] == "Bruno is finished"


@pytest.mark.parametrize(
    ("show", "title", "message"),
    [
        # with no timer the title is the name, and the message says it all
        (None, "Bruno", "vac_and_mop · sweeping"),
        (["phase"], "Bruno", "sweeping"),
        (["program"], "Bruno", "vac_and_mop"),
    ],
)
async def test_vacuum_shows_what_is_chosen(
    hass: HomeAssistant, show: list[str] | None, title: str, message: str
) -> None:
    device_id, vacuum, status, _, _ = add_roborock(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id, **({} if show is None else {"live_show": show}))

    await set_state(hass, status, "sweeping")
    await set_state(hass, vacuum, "cleaning")
    assert (calls[-1].data["title"], calls[-1].data["message"]) == (title, message)


async def test_vacuum_returning_is_shown(hass: HomeAssistant) -> None:
    """On its way back to its dock, which is a while for some, said though it has no status of its own"""
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id)

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, vacuum, "returning")
    assert calls[-1].data["message"] == "returning"


async def test_vacuum_returning_said_once(hass: HomeAssistant) -> None:
    """With a status saying the same as it heads back, said once"""
    device_id, vacuum, status, _, _ = add_roborock(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)
    await set_state(hass, status, "sweeping")
    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, status, "returning_home")
    await set_state(hass, vacuum, "returning")
    assert calls[-1].data["message"] == "vac_and_mop · returning_home"


async def test_vacuum_live_activity_settings(hass: HomeAssistant) -> None:
    """A vacuum has no time left to show, so no timer to choose, and what's shown left as it comes isn't a setting"""
    device_id, _, _, _, _ = add_roborock(hass)
    mock_supernotify(hass)
    entry = await setup_vacuum(hass, device_id)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["data_schema"] is not None
    fields = {str(k): k for k in schema(result)}
    assert "notify_progress" not in fields
    assert "live_timer" not in fields
    assert fields["live_show"].default() == ["program", "phase", "state"]
    # its progress on the bar, so how often it moves is a choice
    assert fields["live_step"].default() == "5"

    form: dict[str, object] = {"start": {}, "end": {}, "notify": {}}
    await hass.config_entries.options.async_configure(
        result["flow_id"], form | {"live_show": ["state", "phase", "program"]}
    )
    await hass.async_block_till_done()
    assert entry.options == {}
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], form | {"live_show": ["state", "phase"]})
    await hass.async_block_till_done()
    assert entry.options == {"live_show": ["phase", "state"]}
    # and nothing ticked is nothing shown
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], form | {"live_show": []})
    await hass.async_block_till_done()
    assert entry.options == {"live_show": []}


async def test_vacuum_setting_off_is_one_update(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """As a real Roborock set off: its progress and status changing four times in the first 16 seconds, which sent
    one after another, each as another start, left a second Live Activity that nothing updated or ended"""
    device_id, vacuum, status, _, progress = add_roborock(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id)

    with (
        patch("custom_components.appliance_autonotify.watcher.LIVE_SETTLE", 30),
        patch("custom_components.appliance_autonotify.watcher.LIVE_HOLD", 5),
    ):
        await set_state(hass, status, "sweeping")
        await set_state(hass, vacuum, "cleaning")
        await advance(hass, freezer, 4)
        await set_state(hass, progress, "0")
        await set_state(hass, status, "relocating")
        for seconds, state in ((9, "sweeping"), (2, "transitioning"), (1, "sweeping")):
            await advance(hass, freezer, seconds)
            await set_state(hass, status, state)
        assert [c.data["message"] for c in calls] == ["Bruno started"]
        await advance(hass, freezer, 14)
        assert [(c.data["message"], c.data["extra_data"].get("progress")) for c in calls[1:]] == [
            ("vac_and_mop · sweeping", 0)
        ]

        # transitioning between rooms for a moment, which leaves it as it was, so nothing to send
        await set_state(hass, status, "transitioning")
        await advance(hass, freezer, 2)
        await set_state(hass, status, "sweeping")
        await advance(hass, freezer, 10)
    assert len(calls) == 2


async def test_vacuum_progress_shown_as_it_gets_going(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """As a real Roborock reported it, taking ten minutes to get to 5%, with a few more minutes to 15%: nothing till the
    phone has had time to give the new Live Activity's token, then each percent of the first five, and every five after"""
    device_id, vacuum, status, mode, progress = add_roborock(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(mode, "vacuum")
    await setup_vacuum(hass, device_id)
    reported = (
        (4, status, "relocating"), (9, progress, "0"), (70, mode, "vac_and_mop"), (89, status, "sweep_and_mop"),
        (309, progress, "1"), (380, progress, "2"), (488, progress, "3"), (549, progress, "4"), (610, progress, "5"),
        (622, progress, "6"), (668, progress, "7"), (682, progress, "8"), (728, progress, "9"), (789, progress, "12"),
        (848, progress, "14"), (858, progress, "15"), (908, progress, "17"),
    )  # fmt: skip
    with (
        patch("custom_components.appliance_autonotify.watcher.LIVE_SETTLE", LIVE_SETTLE),
        patch("custom_components.appliance_autonotify.watcher.LIVE_HOLD", 5),
    ):
        await set_state(hass, status, "sweeping")
        await set_state(hass, vacuum, "cleaning")
        sent: list[tuple[int, int | None]] = []
        due = {at: (entity_id, value) for at, entity_id, value in reported}
        for elapsed in range(1, 920):
            await advance(hass, freezer, 1)
            if elapsed in due:
                await set_state(hass, *due[elapsed])
            sent += [(elapsed, call.data["extra_data"].get("progress")) for call in calls[1:][len(sent) :]]
    assert [progress for _, progress in sent] == [0, 1, 2, 3, 4, 5, 12, 15]
    # never sent close together, which would reach the phone as more than one Live Activity
    assert all(later - earlier >= 30 for (earlier, _), (later, _) in pairwise(sent))
    assert sent[0][0] >= 180


def finished(calls: list[ServiceCall]) -> bool:
    return any(call.data["message"] == "Bruno is finished" for call in calls)


async def test_vacuum_with_nothing_to_go_back_for_is_over_once_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """With no mop, tank or bin of its own, as far as its integration says, straight back from cleaning is the end,
    after the usual wait, rather than half an hour for it to set off again (#107, #108)"""
    device_id, vacuum = add_vacuum(hass, platform="narwal")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)
    assert not entry.runtime_data.returns_partway

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 600)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE - 1)
    assert not finished(calls)
    await advance(hass, freezer, 1)
    assert finished(calls)


async def test_vacuum_with_a_water_tank_may_go_back_part_way_through(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    device_id, vacuum = add_vacuum(hass)
    add_sensor(hass, device_id, "binary_sensor", "water_shortage", "problem", translation_key="water_shortage")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)
    assert entry.runtime_data.returns_partway

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 600)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert not finished(calls)
    await advance(hass, freezer, VACUUM_MIDWAY_SETTLE - VACUUM_SETTLE)
    assert finished(calls)


async def test_vacuum_chosen_not_to_go_back_part_way_through(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Chosen otherwise than its water tank makes likely"""
    device_id, vacuum = add_vacuum(hass)
    add_sensor(hass, device_id, "binary_sensor", "water_shortage", "problem", translation_key="water_shortage")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, returns_partway=False)

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 600)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert finished(calls)


@pytest.mark.parametrize("washing_from", ["returning", "docked"])
async def test_vacuum_back_to_wash_its_mop_by_its_own_status(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, washing_from: str
) -> None:
    """Roborock says when it's going back to wash its mop, which isn't the end, whether it says so on its way or only
    once back, though it has nothing else to say it goes back part way through"""
    device_id, vacuum, status, _, progress = add_roborock(hass)
    calls = mock_supernotify(hass)
    entry = await setup_vacuum(hass, device_id)
    assert not entry.runtime_data.returns_partway

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, progress, "40")
    await advance(hass, freezer, 600)
    if washing_from == "returning":
        await set_state(hass, status, "going_to_wash_the_mop")
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await set_state(hass, status, "washing_the_mop")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert not finished(calls)

    # and off again, the same cleaning
    await set_state(hass, status, "sweeping")
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, VACUUM_MIDWAY_SETTLE)
    assert not finished(calls)


async def test_vacuum_partway_setting_follows_what_it_has_until_chosen(hass: HomeAssistant) -> None:
    device_id, vacuum = add_vacuum(hass)
    add_sensor(hass, device_id, "binary_sensor", "water_shortage", "problem", translation_key="water_shortage")
    mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    end = next(v for k, v in schema(result).items() if k == "end").schema.schema
    fields = {str(k): k for k in end}
    assert fields["returns_partway"].default() is True

    # left as it is, so not a setting
    form: dict[str, object] = {"start": {}, "end": {"returns_partway": True}, "notify": {}}
    await hass.config_entries.options.async_configure(result["flow_id"], form)
    await hass.async_block_till_done()
    assert "returns_partway" not in entry.options

    result = await hass.config_entries.options.async_init(entry.entry_id)
    form = {"start": {}, "end": {"returns_partway": False}, "notify": {}}
    await hass.config_entries.options.async_configure(result["flow_id"], form)
    await hass.async_block_till_done()
    assert entry.options["returns_partway"] is False


async def test_vacuum_whose_dock_empties_its_dustbin_is_over_once_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """As a Roborock Q7 has it, with Dust collection and Empty dustbin but no mop or water tank: its dock empties its
    dustbin once the cleaning is over, which is no reason to go back part way through"""
    device_id, vacuum = add_vacuum(hass)
    add_sensor(hass, device_id, "switch", "dust_collection", None, translation_key="dust_collection")
    add_sensor(hass, device_id, "button", "empty_dustbin", None, translation_key="empty_dustbin")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)
    assert not entry.runtime_data.partway_default

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 600)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert finished(calls)


async def test_vacuum_without_progress_has_no_choice_of_steps(hass: HomeAssistant) -> None:
    device_id, vacuum = add_vacuum(hass)
    mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "live_step" not in {str(k) for k in schema(result)}


async def test_vacuum_settings_say_what_it_goes_by(hass: HomeAssistant) -> None:
    """As a roborock.vacuum.ss07 has it: no mop or water tank, no Cleaning sensor and no sensors of faults, said in the
    Capabilities section of its settings with its make and model, so it's clear why it does what it does"""
    device_id, _, _, _, progress = add_roborock(hass)
    dr.async_get(hass).async_update_device(device_id, manufacturer="Roborock", model="roborock.vacuum.ss07")
    hass.states.async_set(progress, "100", {"friendly_name": "Bruno Cleaning progress"})
    mock_supernotify(hass)
    entry = await setup_vacuum(hass, device_id, grace_period=300)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert placeholders(result)["about"] == (
        "Roborock roborock.vacuum.ss07 through roborock: Supported. "
        "Over 5 min after it's back on its dock, since it isn't expected to go back part way through. "
        "No sensor of whether it's still cleaning, so a recharge part way through can look like the end. "
        "Progress from “Bruno Cleaning progress”. "
        "No sensors of faults, so none are notified."
    )


def add_roomba_plus(hass: HomeAssistant) -> tuple[str, str, str, str, str, str]:
    """An iRobot Roomba i7 through Roomba+, with its Status, Mission progress, Mission estimated end and Map learning,
    returning its device and those entities (#114)"""
    device_id, vacuum = add_vacuum(hass, platform="roomba_plus")
    phase = add_sensor(hass, device_id, "sensor", "phase", None, translation_key="phase")
    progress = add_sensor(hass, device_id, "sensor", "mission_progress", None, "%", translation_key="mission_progress")
    end = add_sensor(hass, device_id, "sensor", "estimated_end_time", "timestamp", translation_key="estimated_end_time")
    learning = add_sensor(hass, device_id, "sensor", "map_learning", None, "%", translation_key="map_learning")
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(phase, "charging")
    # held from the mission before, as Roomba+ keeps it till the next one gets going
    hass.states.async_set(progress, "100")
    hass.states.async_set(end, "unknown")
    hass.states.async_set(learning, "90")
    return device_id, vacuum, phase, progress, end, learning


async def test_roomba_plus_progress_and_estimated_end(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A Roomba i7 through Roomba+ has its Live Activity show its mission's progress and count down to its estimated
    end, rather than only that it started, its status of running saying nothing more (#114)"""
    device_id, vacuum, phase, progress, end, _ = add_roomba_plus(hass)
    calls = mock_supernotify(hass)
    entry = await setup_vacuum(hass, device_id)

    await set_state(hass, phase, "running")
    await set_state(hass, vacuum, "cleaning")
    assert [c.data["message"] for c in calls] == ["Bruno started"]
    await advance(hass, freezer, LIVE_SETTLE)
    finish = dt_util.utcnow().replace(microsecond=0) + timedelta(minutes=17)
    await set_state(hass, end, finish.isoformat())
    await set_state(hass, progress, "0")
    extra = calls[-1].data["extra_data"]
    assert (calls[-1].data["message"], extra["progress"], extra["when"]) == (
        "0% complete",
        0,
        int(finish.timestamp()),
    )
    await advance(hass, freezer, 600)
    await set_state(hass, progress, "68")
    assert calls[-1].data["extra_data"]["progress"] == 68

    # and its settings say what it goes by, with a countdown to choose
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "Time left from “bruno estimated end time”." in placeholders(result)["about"]
    assert "live_timer" in {str(k) for k in schema(result)}


async def test_roomba_plus_back_to_recharge_part_way(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Back on its dock to recharge part way through, by its own status, is the same mission, and its map learning
    reaching 100 on the way isn't its end. Its progress reaching 100 is, soon after it's back (#114)"""
    device_id, vacuum, phase, progress, _, learning = add_roomba_plus(hass)
    calls = mock_supernotify(hass)
    await setup_vacuum(hass, device_id, returns_partway=False)

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, progress, "40")
    await set_state(hass, learning, "100")
    await advance(hass, freezer, 1200)
    await set_state(hass, phase, "docking_mid_mission")
    await set_state(hass, vacuum, "returning")
    await advance(hass, freezer, 60)
    await set_state(hass, phase, "charging_mid_mission")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert not finished(calls)

    await set_state(hass, phase, "resumed")
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1200)
    await set_state(hass, progress, "100")
    await set_state(hass, phase, "returning_after_mission")
    await set_state(hass, vacuum, "returning")
    await advance(hass, freezer, 60)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_COMPLETE_SETTLE)
    assert finished(calls)


async def test_vacuum_quirks_offered_as_its_integration_has_them(hass: HomeAssistant) -> None:
    """In a section of their own, each on as its integration is known to have it, or on where nothing is known, and a
    setting only once changed from that, so it goes on following its integration (#116)"""
    device_id, vacuum = add_vacuum(hass, platform="ecovacs")
    mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)
    assert entry.runtime_data.quirks == {"docked_on_leaving": True, "progress_held": True, "error_replayed": True}

    result = await hass.config_entries.options.async_init(entry.entry_id)
    quirks = next(v for k, v in schema(result).items() if k == "quirks")
    assert quirks.options == {"collapsed": True}
    fields = {str(k): k.default() for k in quirks.schema.schema}
    assert fields == {"quirk_docked_on_leaving": True, "quirk_progress_held": True, "quirk_error_replayed": True}

    form: dict[str, object] = {
        "start": {},
        "end": {},
        "notify": {},
        "quirks": {"quirk_docked_on_leaving": True, "quirk_progress_held": True, "quirk_error_replayed": False},
    }
    await hass.config_entries.options.async_configure(result["flow_id"], form)
    await hass.async_block_till_done()
    assert {k: v for k, v in entry.options.items() if k.startswith("quirk_")} == {"quirk_error_replayed": False}
    assert entry.runtime_data.quirks["error_replayed"] is False


async def test_vacuum_error_not_replayed_is_stuck_sooner(hass: HomeAssistant) -> None:
    """With its integration taken not to report past errors again, stuck is told after half a minute, not ten"""
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "cleaning")
    await setup_vacuum(hass, device_id, quirk_error_replayed=False)

    await set_state(hass, vacuum, "error")
    await pass_time(hass, VACUUM_ERROR_SETTLE - 1)
    assert calls == []
    await pass_time(hass, VACUUM_ERROR_SETTLE)
    assert calls[-1].data["message"] == "Bruno needs help"


async def test_vacuum_not_docked_on_leaving_is_over_once_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """With its integration taken not to report it docked as it sets off, back within moments is the end as usual,
    rather than left three hours"""
    device_id, vacuum = add_vacuum(hass, platform="narwal")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, quirk_docked_on_leaving=False)

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1)
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert finished(calls)


async def test_vacuum_progress_not_held_shown_from_the_start(hass: HomeAssistant) -> None:
    """With its integration taken not to keep the 100 from the cleaning before, its progress is shown as it comes"""
    device_id, vacuum, _, _, progress = add_roborock(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(progress, "0")
    await setup_vacuum(hass, device_id, quirk_progress_held=False)

    await set_state(hass, vacuum, "cleaning")
    await set_state(hass, progress, "1")
    assert calls[-1].data["extra_data"]["progress"] == 1


async def test_vacuum_capabilities_in_diagnostics(hass: HomeAssistant) -> None:
    """What it can be seen to have, its status saying why it went back by its list of states, and its quirks"""
    device_id, vacuum = add_vacuum(hass)
    status = add_sensor(hass, device_id, "sensor", "status", "enum", translation_key="status")
    er.async_get(hass).async_update_entity(status, capabilities={"options": ["sweeping", "washing_the_mop"]})
    add_running(hass, device_id, "in_cleaning")
    mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["watcher"]["capabilities"] == ["partway_status", "running_sensor"]
    assert diagnostics["watcher"]["quirks"] == {
        "docked_on_leaving": True,
        "progress_held": True,
        "error_replayed": True,
    }


async def test_roborock_q7_status_is_its_status(hass: HomeAssistant) -> None:
    """A Roborock Q7's status has a key of its own, shown as what it's doing like any other's (#116)"""
    device_id, vacuum = add_vacuum(hass)
    status = add_sensor(hass, device_id, "sensor", "q7_status", "enum", translation_key="q7_status")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    hass.states.async_set(status, "charging")
    await setup_vacuum(hass, device_id)

    await set_state(hass, status, "sweeping")
    await set_state(hass, vacuum, "cleaning")
    assert calls[-1].data["message"] == "sweeping"


async def test_vacuum_of_an_unknown_integration_in_diagnostics(hass: HomeAssistant) -> None:
    """Its own integration and its support, rather than those of the profile for any integration not known here,
    which said none and supported (#107)"""
    device_id, vacuum = add_vacuum(hass, platform="narwal")
    mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["platform"] == {
        "platform": "narwal",
        "name": "narwal",
        "status": "supported",
        "support": "best_effort",
    }


async def test_roomba_plus_is_in_beta(hass: HomeAssistant) -> None:
    """Written from its source, so labelled as beta, traced through its first cycles and asked about, and expected to have its progress and estimated end, which a Roomba 980 hasn't"""
    device_id, *_ = add_roomba_plus(hass)
    mock_supernotify(hass)
    entry = await setup_vacuum(hass, device_id)
    assert appliance_beta(hass, device_id)
    assert entry.title.endswith(f" - roomba_plus{BETA_LABEL}")
    assert entry.runtime_data.support == "partial"
    assert entry.runtime_data.trace is not None
    assert entry.runtime_data.profile.expects <= entry.runtime_data.capabilities


async def test_vacuum_with_an_identifier_of_three_parts(hass: HomeAssistant) -> None:
    """One its integration identifies by more than a domain and an id is set up as any other"""
    device_id, _ = add_vacuum(hass)
    dr.async_get(hass).async_update_device(
        device_id,
        new_identifiers=cast("Any", {("roborock", "hub", "Bruno")}),
    )
    entry = await setup_vacuum(hass, device_id)
    assert entry.state is ConfigEntryState.LOADED
