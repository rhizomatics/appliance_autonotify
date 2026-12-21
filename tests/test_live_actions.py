"""The Live Activity through Supernotify's live actions, on by default (Supernotify RFC0005)"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
import yaml
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr

from custom_components.appliance_autonotify.compat import LINKED_DEVICES

from .conftest import FakeAppliance, add_appliance, mock_supernotify, schema, setup_watcher, supernotify_version

# shared with Supernotify, whose tests check it accepts these calls and what it sends phones for them
LIVE_CALLS: dict[str, list[dict[str, Any]]] = yaml.safe_load(
    (Path(__file__).parent / "fixtures" / "live_calls.yaml").read_text()
)
LIVE = {"live_actions": True}


def mock_live(hass: HomeAssistant) -> list[ServiceCall]:
    """Supernotify's live actions, all their calls in the order made"""
    calls: list[ServiceCall] = []

    async def record(call: ServiceCall) -> None:
        calls.append(call)

    for action in ("live_start", "live_update", "live_end"):
        hass.services.async_register("supernotify", action, record)
    return calls


async def set_state(hass: HomeAssistant, entity_id: str, state: str) -> None:
    hass.states.async_set(entity_id, state)
    await hass.async_block_till_done()


def _tracker(hass: HomeAssistant) -> dict[str, str]:
    """The tracker of the one appliance set up: its own device, as the entry registered it, or before Home Assistant
    had one for each entry, the appliance's"""
    entry = hass.config_entries.async_entries("appliance_autonotify")[0]
    own = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    return {"tracker_device_id": own[0].id if own else entry.data["device_id"]}


async def _setup(
    hass: HomeAssistant, options: dict[str, Any] | None = None
) -> tuple[FakeAppliance, list[ServiceCall], list[ServiceCall]]:
    appliance = add_appliance(hass)
    notified = mock_supernotify(hass)
    live = mock_live(hass)
    await setup_watcher(hass, appliance, LIVE | (options or {}))
    return appliance, notified, live


async def test_cycle_through_live_actions(hass: HomeAssistant) -> None:
    appliance, notified, live = await _setup(hass, {"notify_start": True})

    await set_state(hass, appliance.cycle, "run")

    assert [c.service for c in live] == ["live_start"]
    assert live[0].data == {
        **_tracker(hass),
        "title": "Dishwasher",
        "message": "Dishwasher started",
        "icon": "mdi:dishwasher",
    }
    # the start notification has nothing of the Live Activity about it
    assert [c.data["message"] for c in notified] == ["Dishwasher started"]
    assert "extra_data" not in notified[0].data

    await set_state(hass, appliance.finish_time, "2026-10-06T21:44:16+00:00")
    await set_state(hass, appliance.progress, "12")

    update = live[-1]
    assert update.service == "live_update"
    assert update.data["tracker_device_id"] == _tracker(hass)["tracker_device_id"]
    assert update.data["progress"] == 12
    assert update.data["finish_at"] == "2026-10-06T21:44:16+00:00"
    # no quiet notification of its own any more
    assert len(notified) == 1
    del live[:]

    await set_state(hass, appliance.cycle, "finished")

    # closed at once, the end notification being what's seen
    assert [(c.service, c.data) for c in live] == [("live_end", {**_tracker(hass), "grace_period": 0})]
    # the end notification as before, and nothing sent to clear the Live Activity
    assert [c.data["message"] for c in notified[1:]] == ["Dishwasher is finished"]
    assert not any("mobile_push_clear_notification" in c.data.get("extra_data", {}) for c in notified)


@pytest.mark.end_summary
async def test_finished_with_no_end_notification_shows_the_end(hass: HomeAssistant) -> None:
    """The end as it comes, without the summary line of what the cycle came to, which is for the end notification"""
    appliance, notified, live = await _setup(hass, {"notify_end": False})

    await set_state(hass, appliance.cycle, "run")
    await set_state(hass, appliance.cycle, "finished")

    assert [(c.service, c.data) for c in live[1:]] == [
        ("live_end", {**_tracker(hass), "title": "Dishwasher", "message": "Dishwasher is finished"})
    ]
    assert notified == []


async def test_updates_have_only_what_has_changed(hass: HomeAssistant) -> None:
    appliance, _notified, live = await _setup(hass, {"dashboard": None})

    await set_state(hass, appliance.cycle, "run")
    await set_state(hass, appliance.progress, "12")
    await set_state(hass, appliance.progress, "40")

    assert [c.service for c in live] == ["live_start", "live_update", "live_update"]
    # with no phase, the message stays the one it started with, the bar showing how far along it is
    assert live[1].data == {**_tracker(hass), "progress": 12}
    assert live[2].data == {**_tracker(hass), "progress": 40}


async def test_update_message_is_what_it_is_doing(hass: HomeAssistant) -> None:
    appliance, _notified, live = await _setup(hass, {"dashboard": None})
    await set_state(hass, appliance.cycle, "run")

    hass.states.async_set(appliance.program, "Eco")
    await set_state(hass, appliance.progress, "12")

    assert live[-1].data == {**_tracker(hass), "message": "Eco", "progress": 12}


async def test_with_a_timer_the_program_in_the_title_and_the_message_as_started(hass: HomeAssistant) -> None:
    appliance, _notified, live = await _setup(hass, {"dashboard": None})
    hass.states.async_set(appliance.program, "Eco")
    hass.states.async_set(appliance.finish_time, "2026-10-06T21:44:16+00:00")
    await set_state(hass, appliance.cycle, "run")

    await set_state(hass, appliance.progress, "12")

    assert (live[0].data["title"], live[0].data["message"]) == ("Dishwasher · Eco", "Dishwasher started")
    # no "12% complete", the bar showing that already
    assert live[1].data == {**_tracker(hass), "progress": 12}


@pytest.mark.skipif(not LINKED_DEVICES, reason="no device of its own before a device belonged to one config entry")
async def test_tracker_is_the_appliances_own_device(hass: HomeAssistant) -> None:
    """An appliance watched through its own integration has no device of its own, its entities being on its device"""
    appliance, _notified, live = await _setup(hass)

    await set_state(hass, appliance.cycle, "run")

    assert live[0].data["tracker_device_id"] == appliance.device_id
    assert "tracker_id" not in live[0].data


async def test_tracker_is_the_appliances_device_with_none_of_its_own(hass: HomeAssistant) -> None:
    with patch("custom_components.appliance_autonotify.device.LINKED_DEVICES", False):
        appliance, _notified, live = await _setup(hass)
        await set_state(hass, appliance.cycle, "run")

    assert live[0].data["tracker_device_id"] == appliance.device_id


async def test_tracker_is_its_tag_with_no_device_at_all(hass: HomeAssistant) -> None:
    with (
        patch("custom_components.appliance_autonotify.device.LINKED_DEVICES", False),
        patch("custom_components.appliance_autonotify.watcher.source_device", return_value=None),
    ):
        appliance, _notified, live = await _setup(hass)
        await set_state(hass, appliance.cycle, "run")

    assert "tracker_device_id" not in live[0].data
    assert live[0].data["tracker_id"]


async def test_start_is_only_the_live_activity_unless_asked_for(hass: HomeAssistant) -> None:
    appliance, notified, live = await _setup(hass)

    await set_state(hass, appliance.cycle, "run")

    assert [c.service for c in live] == ["live_start"]
    assert notified == []


async def test_aborted_cycle_closes_the_live_activity(hass: HomeAssistant) -> None:
    appliance, notified, live = await _setup(hass)

    await set_state(hass, appliance.cycle, "run")
    await set_state(hass, appliance.cycle, "aborting")

    assert [(c.service, c.data) for c in live[1:]] == [("live_end", _tracker(hass))]
    assert notified == []


async def test_no_wait_of_its_own_for_the_live_activity_to_open(hass: HomeAssistant) -> None:
    # Supernotify holds what's sent while it opens
    with patch("custom_components.appliance_autonotify.watcher.LIVE_SETTLE", 180):
        appliance, _notified, live = await _setup(hass)
        await set_state(hass, appliance.cycle, "run")
        await set_state(hass, appliance.progress, "1")

    assert [c.service for c in live] == ["live_start", "live_update"]


async def test_targets_chosen_go_with_the_start_alone(hass: HomeAssistant) -> None:
    target = {"entity_id": ["person.alice"]}
    appliance, _notified, live = await _setup(hass, {"target": target})

    await set_state(hass, appliance.cycle, "run")
    await set_state(hass, appliance.progress, "1")

    assert live[0].data["target"] == target
    assert "target" not in live[1].data


async def test_without_live_actions_in_supernotify_as_before(hass: HomeAssistant) -> None:
    appliance = add_appliance(hass)
    notified = mock_supernotify(hass)
    await setup_watcher(hass, appliance, LIVE)

    await set_state(hass, appliance.cycle, "run")
    await set_state(hass, appliance.progress, "1")

    assert notified[-1].data["extra_data"]["live_update"] is True


async def test_live_actions_on_by_default(hass: HomeAssistant) -> None:
    appliance = add_appliance(hass)
    mock_supernotify(hass)
    live = mock_live(hass)
    await setup_watcher(hass, appliance)

    await set_state(hass, appliance.cycle, "run")

    assert [c.service for c in live] == ["live_start"]


async def test_live_actions_switched_off_as_before(hass: HomeAssistant) -> None:
    appliance, notified, live = await _setup(hass, {"live_actions": False})

    await set_state(hass, appliance.cycle, "run")
    await set_state(hass, appliance.progress, "1")

    assert live == []
    assert notified[-1].data["extra_data"]["live_update"] is True


async def test_live_actions_offered_under_advanced(hass: HomeAssistant) -> None:
    appliance = add_appliance(hass)
    mock_supernotify(hass)
    entry = await setup_watcher(hass, appliance)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    # not without Supernotify's live actions
    assert "advanced" not in {str(k) for k in schema(result)}
    hass.config_entries.options.async_abort(result["flow_id"])

    mock_live(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    advanced = schema(result)[next(k for k in schema(result) if str(k) == "advanced")]
    assert [str(k) for k in advanced.schema.schema] == ["live_actions"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "notify_start": False,
            "notify_end": True,
            "start": {},
            "end": {},
            "notify": {},
            "advanced": {"live_actions": False},
        },
    )
    assert entry.options["live_actions"] is False


# the calls shared with Supernotify, made for each kind of cycle


def _shape(steps: list[dict[str, Any]]) -> tuple[list[str], dict[str, set[str]]]:
    """The actions in the order made, each run of updates as one, and the fields each action may have"""
    actions: list[str] = []
    fields: dict[str, set[str]] = {}
    for step in steps:
        if not (action := step.get("call")):
            continue
        if not actions or actions[-1] != action:
            actions.append(action)
        fields.setdefault(action, set()).update(step["data"])
    return actions, fields


@pytest.mark.parametrize(
    ("cycle", "finish_time", "progress", "finished", "notify_end"),
    [
        ("finish_time", "2026-10-06T21:44:16+00:00", "40", True, False),
        ("progress_only", None, "60", True, True),
        ("neither", None, None, False, True),
    ],
)
async def test_calls_have_the_shape_shared_with_supernotify(
    hass: HomeAssistant, cycle: str, finish_time: str | None, progress: str | None, finished: bool, notify_end: bool
) -> None:
    # as the Supernotify that takes a source, so that's checked too
    supernotify_version(hass, "2.22.0")
    appliance, _notified, live = await _setup(hass, {"dashboard": None, "notify_end": notify_end})
    expected_actions, expected_fields = _shape(LIVE_CALLS[cycle])

    await set_state(hass, appliance.cycle, "run")
    if finish_time:
        await set_state(hass, appliance.finish_time, finish_time)
    if progress:
        await set_state(hass, appliance.progress, progress)
    else:
        await set_state(hass, appliance.cycle, "pause")
    await set_state(hass, appliance.cycle, "finished" if finished else "aborting")

    actions, fields = _shape([{"call": c.service, "data": c.data} for c in live])
    assert actions == expected_actions
    for action, given in fields.items():
        # the dashboard to open isn't chosen here, so `url` may be left out
        assert given <= expected_fields[action], action
    updates = fields["live_update"]
    assert ("finish_at" in updates) is ("finish_at" in expected_fields["live_update"])
    assert ("progress" in updates) is ("progress" in expected_fields["live_update"])
    assert ("message" in fields["live_end"]) is ("message" in expected_fields["live_end"])
    assert ("grace_period" in fields["live_end"]) is ("grace_period" in expected_fields["live_end"])
    assert "source" in fields["live_start"]


def test_shared_calls_kept_in_step_with_supernotify() -> None:
    """Where Supernotify is checked out beside this, the shared file is the same in both"""
    theirs = (
        Path(__file__).parents[2]
        / "supernotify"
        / "tests"
        / "components"
        / "supernotify"
        / "fixtures"
        / "live_calls.yaml"
    )
    if not theirs.exists():
        pytest.skip("Supernotify not checked out beside this")
    assert (Path(__file__).parent / "fixtures" / "live_calls.yaml").read_text() == theirs.read_text()
