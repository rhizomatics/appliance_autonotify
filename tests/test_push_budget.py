"""How many pushes a long cycle sends each phone, since the push service of the Home Assistant app limits each phone to
so many a day, and a washer can run for 6 hours"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

import pytest
from homeassistant.util import dt as dt_util

from custom_components.appliance_autonotify.const import LIVE_HOLD_MAX

from .conftest import FakeAppliance, add_appliance, mock_supernotify, setup_watcher
from .test_live_actions import mock_live
from .test_watcher import pass_time, set_state

if TYPE_CHECKING:
    from freezegun.api import FrozenDateTimeFactory
    from homeassistant.core import HomeAssistant, ServiceCall

CYCLE_MINUTES = 6 * 60
# a day's pushes for each phone, as a user found it, of which one cycle should take only a small part
DAILY_LIMIT = 360


async def long_cycle(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, live_actions: bool, moved_every: int = 0
) -> list[ServiceCall]:
    """A multi-hour cycle reported each minute, in simulated time, its progress climbing steadily, and its finish either
    fixed or, every so many minutes, put back 3 minutes then forward again, as a washer re-estimating can, returning
    every call made, each a push to every phone"""
    appliance = add_appliance(hass, name="Washer")
    notified = mock_supernotify(hass)
    live = mock_live(hass)
    hass.states.async_set(appliance.cycle, "ready")
    await setup_watcher(hass, appliance, {"live_actions": live_actions})
    finish = dt_util.utcnow() + timedelta(minutes=CYCLE_MINUTES)
    hass.states.async_set(appliance.finish_time, finish.isoformat())
    await set_state(hass, appliance.cycle, "run")
    for minute in range(1, CYCLE_MINUTES):
        freezer.tick(60)
        hass.states.async_set(appliance.progress, str(minute * 100 // CYCLE_MINUTES))
        if moved_every and minute % moved_every == 0:
            finish += timedelta(minutes=3 if minute % (2 * moved_every) else -3)
            hass.states.async_set(appliance.finish_time, finish.isoformat())
        await pass_time(hass, 0)
    freezer.tick(60)
    await set_state(hass, appliance.cycle, "finished")
    await pass_time(hass, 0)
    return notified + live


@pytest.mark.parametrize("live_actions", [True, False])
async def test_long_cycle_sends_few_pushes(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, live_actions: bool
) -> None:
    """Progress sent only in steps, so a 6-hour cycle with a steady finish sends about 30, however long it runs"""
    calls = await long_cycle(hass, freezer, live_actions)
    assert len(calls) <= 30


@pytest.mark.parametrize("live_actions", [True, False])
async def test_long_cycle_with_a_moving_finish_stays_within_budget(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, live_actions: bool
) -> None:
    """A finish re-estimated every minute, which sent close to 400 pushes in 6 hours, more than a phone's daily limit,
    taking no more than a small part of it"""
    calls = await long_cycle(hass, freezer, live_actions, moved_every=1)
    assert len(calls) <= DAILY_LIMIT // 6


@pytest.mark.parametrize(
    ("step", "marks"),
    [
        # finer than usual, by single points at the start and the end
        ("2", [*range(1, 5), *range(6, 90, 2), *range(90, 101)]),
        # as usual
        ("5", [1, 2, 3, 4, *range(5, 90, 5), *range(90, 101, 2)]),
        # coarser, without the single points at the start, and only halved towards the end
        ("10", [*range(10, 90, 10), 90, 95, 100]),
        ("20", [20, 40, 60, 80, 90, 100]),
    ],
)
async def test_progress_sent_by_the_step_chosen(hass: HomeAssistant, step: str, marks: list[int]) -> None:
    appliance = add_appliance(hass)
    entry = await setup_watcher(hass, appliance, {"live_step": step})
    watcher = entry.runtime_data
    assert sorted({watcher._mark(progress) for progress in range(101)} - {0}) == marks


async def finish_moved(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, appliance: FakeAppliance, minutes: float
) -> None:
    state = hass.states.get(appliance.finish_time)
    assert state is not None
    finish = dt_util.parse_datetime(state.state)
    assert finish is not None
    hass.states.async_set(appliance.finish_time, (finish + timedelta(minutes=minutes)).isoformat())
    await hass.async_block_till_done()
    freezer.tick(LIVE_HOLD_MAX)
    await pass_time(hass, 0)


async def test_finish_moving_a_little_is_spaced_out(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """An hour from the end, a few minutes either way is sent no more than every quarter of an hour, while a move of
    more than that goes at once, so the countdown doesn't run out"""
    appliance = add_appliance(hass)
    live = mock_live(hass)
    mock_supernotify(hass)
    hass.states.async_set(appliance.cycle, "ready")
    hass.states.async_set(appliance.finish_time, (dt_util.utcnow() + timedelta(minutes=60)).isoformat())
    await setup_watcher(hass, appliance, {"live_actions": True})
    await set_state(hass, appliance.cycle, "run")
    sent = len(live)

    await finish_moved(hass, freezer, appliance, 3)
    await finish_moved(hass, freezer, appliance, 3)
    assert len(live) == sent
    freezer.tick(15 * 60)
    await finish_moved(hass, freezer, appliance, -3)
    assert len(live) == sent + 1

    # put back by more than a quarter of what's left
    await finish_moved(hass, freezer, appliance, 20)
    assert len(live) == sent + 2


async def test_finish_moving_a_little_hours_away_is_not_sent(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Four hours from the end, a move of less than a twentieth of the time left, about 12 minutes, changes nothing
    worth a push, till it has moved further"""
    appliance = add_appliance(hass)
    live = mock_live(hass)
    mock_supernotify(hass)
    hass.states.async_set(appliance.cycle, "ready")
    hass.states.async_set(appliance.finish_time, (dt_util.utcnow() + timedelta(hours=5)).isoformat())
    await setup_watcher(hass, appliance, {"live_actions": True})
    await set_state(hass, appliance.cycle, "run")
    sent = len(live)
    freezer.tick(60 * 60)

    await finish_moved(hass, freezer, appliance, 10)
    assert len(live) == sent
    await finish_moved(hass, freezer, appliance, 10)
    assert len(live) == sent + 1
