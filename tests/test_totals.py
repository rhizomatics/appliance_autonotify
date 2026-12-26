from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.appliance_autonotify.const import VACUUM_SETTLE
from custom_components.appliance_autonotify.totals import (
    CycleTotals,
    energy_entity_id,
    energy_price,
    energy_reading,
    format_cost,
    format_duration,
)
from custom_components.appliance_autonotify.watcher import _kept_totals, _totals_kept
from tests.ha_testing import MockConfigEntry

from .conftest import mock_supernotify
from .test_restart import restart, setup_kept_power_watcher
from .test_vacuum import add_sensor, add_vacuum, advance, setup_vacuum
from .test_watcher import set_state, setup_power_watcher

if TYPE_CHECKING:
    from unittest.mock import _patch

    from freezegun.api import FrozenDateTimeFactory
    from homeassistant.core import HomeAssistant

POWER = "sensor.washer_power"
ENERGY = "sensor.washer_energy"
SUMMARY = "📌 Done\n⏱ {duration}\n⚡ {energy}\n💰 {cost}"


def add_plug(hass: HomeAssistant, energy_unit: str = "kWh") -> None:
    """A smart plug, measuring both the power drawn and the energy used, as most do"""
    source = MockConfigEntry(domain="mqtt")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=source.entry_id, identifiers={("mqtt", "plug")})
    registry = er.async_get(hass)
    for key, device_class in (("power", "power"), ("energy", "energy")):
        registry.async_get_or_create(
            "sensor",
            "mqtt",
            key,
            suggested_object_id=f"washer_{key}",
            device_id=device.id,
            config_entry=source,
            original_device_class=device_class,
        )
    hass.states.async_set(
        ENERGY,
        "100.0",
        {"unit_of_measurement": energy_unit, "device_class": "energy", "state_class": "total_increasing"},
    )


def meter_reads(hass: HomeAssistant, reading: str) -> None:
    """The plug's energy meter at a new reading, as it was otherwise"""
    meter = hass.states.get(ENERGY)
    assert meter is not None
    hass.states.async_set(ENERGY, reading, meter.attributes)


def priced(hass: HomeAssistant, *sources: dict[str, Any]) -> _patch[Any]:
    """Energy settings with the grid sources given"""
    hass.config.components.add("energy")

    async def manager(_: HomeAssistant) -> SimpleNamespace:
        return SimpleNamespace(data={"energy_sources": [{"type": "solar"}, *sources]})

    return patch("homeassistant.components.energy.data.async_get_manager", manager)


async def tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float) -> None:
    await advance(hass, freezer, seconds)


async def wash(hass: HomeAssistant, freezer: FrozenDateTimeFactory, used: float, minutes: float = 50) -> None:
    """A wash drawing power for the minutes given, the meter going up by what it used"""
    await set_state(hass, POWER, "1800")
    await tick(hass, freezer, minutes * 60)
    meter_reads(hass, f"{100 + used}")
    await set_state(hass, POWER, "0")
    await tick(hass, freezer, 120)


async def test_end_tells_what_the_cycle_came_to(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    hass.config.currency = "EUR"
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    with priced(hass, {"type": "grid", "number_energy_price": 0.25, "entity_energy_price": None}):
        await setup_power_watcher(hass, grace_period=120, end_message=SUMMARY, end_title="Lavatrice")
        await wash(hass, freezer, 0.74)
    # up to when it stopped drawing power, not once that was believed
    assert calls[-1].data["message"] == "📌 Done\n⏱ 50 min\n⚡ 0.74 kWh\n💰 €0.19"


async def test_reminder_tells_it_again(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    await setup_power_watcher(hass, grace_period=120, reminder=30, end_message="Washed in {duration}")
    await wash(hass, freezer, 0.5, minutes=100)
    assert calls[-1].data["message"] == "Washed in 1 h 40 min"
    await tick(hass, freezer, 30 * 60)
    assert calls[-1].data["message"] == "Washed in 1 h 40 min"


async def test_price_from_an_entity(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    hass.config.currency = "GBP"
    add_plug(hass, energy_unit="Wh")
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    # per MWh, and set the way it was before grid connections, one price per meter
    hass.states.async_set("sensor.tariff", "300", {"unit_of_measurement": "GBP/MWh"})
    source = {
        "type": "grid",
        "flow_from": [{"stat_energy_from": "sensor.meter", "entity_energy_price": "sensor.tariff"}],
    }
    with priced(hass, source):
        await setup_power_watcher(hass, grace_period=120, end_message="{energy}, {cost}")
        await wash(hass, freezer, 2000)
    assert calls[-1].data["message"] == "2.00 kWh, £0.60"


def test_unreadable_meter_reading_is_not_known(hass: HomeAssistant) -> None:
    hass.states.async_set(ENERGY, "lots", {"unit_of_measurement": "kWh"})
    assert energy_reading(hass, ENERGY) is None
    # nor a reading in a unit that isn't energy
    hass.states.async_set(ENERGY, "100", {"unit_of_measurement": "W"})
    assert energy_reading(hass, ENERGY) is None


async def test_no_price_without_one_that_reads(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.tariff", "unknown", {"unit_of_measurement": "GBP/kWh"})
    unreadable = {"type": "grid", "entity_energy_price": "sensor.tariff"}
    with priced(hass, unreadable, {"type": "grid", "entity_energy_price": "sensor.missing"}, {"type": "grid"}):
        assert await energy_price(hass) is None


async def test_no_price_without_energy_settings(hass: HomeAssistant) -> None:
    hass.config.components.add("energy")
    with patch("homeassistant.components.energy.data.async_get_manager", side_effect=RuntimeError("none")):
        assert await energy_price(hass) is None


async def test_nothing_told_that_isnt_known(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    # no energy meter, and no price
    with priced(hass, {"type": "grid", "entity_energy_price": "sensor.gone"}):
        await setup_power_watcher(hass, grace_period=120, end_message="{name} done in {duration} using {energy} {cost}")
        await set_state(hass, POWER, "1800")
        await tick(hass, freezer, 10)
        await set_state(hass, POWER, "0")
        await tick(hass, freezer, 120)
    assert calls[-1].data["message"] == "Washer done in 1 min using"


async def test_meter_reset_part_way_through(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    await setup_power_watcher(hass, grace_period=120, end_message="{duration} {energy}")
    await wash(hass, freezer, -99)
    assert calls[-1].data["message"] == "50 min"


async def test_cycle_under_way_at_startup_has_no_totals(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "1800", {"unit_of_measurement": "W"})
    await setup_power_watcher(hass, grace_period=120, end_message="Washer finished {duration}")
    await set_state(hass, POWER, "0")
    await tick(hass, freezer, 120)
    assert calls[-1].data["message"] == "Washer finished"


async def test_too_short_is_forgotten(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    await setup_power_watcher(hass, grace_period=60, min_duration=300, end_message="{duration}")
    await set_state(hass, POWER, "1800")
    await tick(hass, freezer, 60)
    await set_state(hass, POWER, "0")
    await tick(hass, freezer, 3600)
    assert calls == []
    # so the next cycle is timed from when it began
    await set_state(hass, POWER, "1800")
    await tick(hass, freezer, 1200)
    await set_state(hass, POWER, "0")
    await tick(hass, freezer, 60)
    assert calls[-1].data["message"] == "20 min"


async def test_vacuum_cleaning_is_timed_till_it_was_back(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, end_message="{name}: {duration}")
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1800)
    # back to wash its mop, then out again
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, 120)
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1800)
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert calls[-1].data["message"] == "Bruno: 1 h 2 min"


async def test_durations(hass: HomeAssistant) -> None:
    assert format_duration(hass, timedelta(seconds=20)) == "1 min"
    assert format_duration(hass, timedelta(minutes=8, seconds=20)) == "8 min"
    assert format_duration(hass, timedelta(hours=2)) == "2 h"
    assert format_duration(hass, timedelta(hours=1, minutes=40)) == "1 h 40 min"
    # in the language of Home Assistant
    hass.config.language = "de"
    assert format_duration(hass, timedelta(hours=1, minutes=40)) == "1 Std. 40 Min."
    hass.config.language = "zh-Hans"
    assert format_duration(hass, timedelta(minutes=8)) == "8分钟"
    hass.config.language = "sv"
    assert format_duration(hass, timedelta(hours=2)) == "2 h"


@pytest.mark.parametrize(
    ("language", "currency", "cost"),
    [
        ("en", "USD", "$0.45"),
        ("en", "GBP", "£0.45"),
        ("en", "EUR", "€0.45"),
        # written in letters, so a space between
        ("en", "CHF", "CHF 0.45"),
        ("en", "SEK", "SEK 0.45"),
        ("hi", "INR", "₹0.45"),
        ("nl", "EUR", "€ 0,45"),
        ("it", "EUR", "0,45 €"),
        ("de", "CHF", "0,45 CHF"),
        ("pl", "PLN", "0,45 zł"),
    ],
)
async def test_costs(hass: HomeAssistant, language: str, currency: str, cost: str) -> None:
    hass.config.language = language
    hass.config.currency = currency
    assert format_cost(hass, 0.45) == cost


async def test_start_time_as_it_starts_and_ends(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Rome")
    freezer.move_to("2026-10-19T09:29:00+00:00")
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    await setup_power_watcher(
        hass,
        grace_period=120,
        notify_start=True,
        start_message="🧺 Started at {start_time}",
        end_message="Started at {start_time}, done in {duration}",
    )
    await wash(hass, freezer, 0.5)
    assert calls[0].data["message"] == "🧺 Started at 11:29"
    assert calls[-1].data["message"] == "Started at 11:29, done in 50 min"


async def test_energy_meter_rather_than_what_was_used_since_the_last_reading(hass: HomeAssistant) -> None:
    source = MockConfigEntry(domain="smartthings")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=source.entry_id, identifiers={("smartthings", "x")})
    registry = er.async_get(hass)
    for key, state_class in (("delta", "measurement"), ("energy", "total_increasing"), ("saved", None)):
        entity = registry.async_get_or_create(
            "sensor", "smartthings", key, suggested_object_id=f"dryer_{key}", device_id=device.id, config_entry=source
        )
        attributes = {"device_class": "energy", "unit_of_measurement": "kWh"}
        hass.states.async_set(entity.entity_id, "1", attributes | ({"state_class": state_class} if state_class else {}))
    assert energy_entity_id(hass, device.id) == "sensor.dryer_energy"
    assert energy_entity_id(hass, None) is None


async def test_no_meter_without_one_that_adds_up(hass: HomeAssistant) -> None:
    """An energy sensor that doesn't add up, such as what was used since the last reading, or an estimate, isn't a
    meter, so what it says at the end less what it said at the start isn't what the cycle used"""
    source = MockConfigEntry(domain="smartthings")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=source.entry_id, identifiers={("smartthings", "x")})
    registry = er.async_get(hass)
    for key, state_class in (("delta", "measurement"), ("saved", None)):
        entity = registry.async_get_or_create(
            "sensor", "smartthings", key, suggested_object_id=f"dryer_{key}", device_id=device.id, config_entry=source
        )
        attributes = {"device_class": "energy", "unit_of_measurement": "kWh"}
        hass.states.async_set(entity.entity_id, "1", attributes | ({"state_class": state_class} if state_class else {}))
    assert energy_entity_id(hass, device.id) is None


async def test_nothing_counted_leaves_its_line_out(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A real cold air cycle on a meter that counts in tenths of a kWh, which hadn't moved by the end"""
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id, end_message="Done\n⏱ {duration}\n⚡ {energy}\n💰 {cost}")
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1200)
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert calls[-1].data["message"] == "Done\n⏱ 20 min"


async def test_totals_carried_through_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The wash of 24/10, had Home Assistant restarted part way through it: timed from when it began and metered from
    the reading then, as if it hadn't"""
    await hass.config.async_set_time_zone("Europe/Rome")
    freezer.move_to("2026-10-24T20:44:55+00:00")
    hass.config.currency = "EUR"
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    with priced(hass, {"type": "grid", "number_energy_price": 0.25, "entity_energy_price": None}):
        entry = await setup_power_watcher(
            hass, grace_period=120, end_message="{start_time} · {duration} · {energy} · {cost}"
        )
        await set_state(hass, POWER, "1800")
        await tick(hass, freezer, 40 * 60)
        await restart(hass, entry, freezer, off_for=60)
        await tick(hass, freezer, 36 * 60)
        meter_reads(hass, "100.77")
        await set_state(hass, POWER, "0")
        await tick(hass, freezer, 120)
    assert calls[-1].data["message"] == "22:44 · 1 h 17 min · 0.77 kWh · €0.19"


async def test_totals_up_to_the_stop_before_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Stopped before Home Assistant restarted in the wait to see it doesn't carry on, so timed till then"""
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    entry = await setup_power_watcher(hass, grace_period=120, end_message="{duration}")
    await set_state(hass, POWER, "1800")
    await tick(hass, freezer, 50 * 60)
    await set_state(hass, POWER, "0")
    await tick(hass, freezer, 30)
    await restart(hass, entry, freezer, off_for=20)
    await tick(hass, freezer, 70)
    assert calls[-1].data["message"] == "50 min"


async def test_vacuum_timed_till_back_before_a_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id, end_message="{name}: {duration}")
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1800)
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, 60)
    await restart(hass, entry, freezer, off_for=60)
    await advance(hass, freezer, VACUUM_SETTLE)
    assert calls[-1].data["message"] == "Bruno: 30 min"


async def test_reminder_after_a_restart_tells_what_the_cycle_came_to(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    entry = await setup_power_watcher(hass, grace_period=120, reminder=30, end_message="{energy} in {duration}")
    await wash(hass, freezer, 0.5)
    assert calls[-1].data["message"] == "0.50 kWh in 50 min"
    told = len(calls)
    await restart(hass, entry, freezer, off_for=60)
    await tick(hass, freezer, 30 * 60)
    assert len(calls) == told + 1
    assert calls[-1].data["message"] == "0.50 kWh in 50 min"


async def test_stopped_while_off_has_no_duration(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    entry = await setup_power_watcher(hass, grace_period=120, end_message="Washed\n⏱ {duration}\n⚡ {energy}")
    await set_state(hass, POWER, "1800")
    await tick(hass, freezer, 50 * 60)
    meter_reads(hass, "100.5")
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    # at rest by the time Home Assistant is back an hour later
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    freezer.tick(3600)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await tick(hass, freezer, 120)
    # how long it ran isn't known, with no telling when it stopped, but what it used is
    assert calls[-1].data["message"] == "Washed\n⚡ 0.50 kWh"


async def test_kept_by_a_version_without_totals_timed_from_its_start(
    hass: HomeAssistant, hass_storage: dict[str, Any], freezer: FrozenDateTimeFactory
) -> None:
    """Kept with when it started but nothing of its totals, so timed from then, with nothing metered"""
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "1800", {"unit_of_measurement": "W"})
    started = dt_util.utcnow() - timedelta(minutes=40)
    await setup_kept_power_watcher(
        hass,
        hass_storage,
        timedelta(minutes=1),
        options={"end_message": "{duration} {energy}"},
        started_at=started.isoformat(),
    )
    await tick(hass, freezer, 10 * 60)
    meter_reads(hass, "100.5")
    await set_state(hass, POWER, "0")
    await tick(hass, freezer, 120)
    assert calls[-1].data["message"] == "50 min"


async def clean(hass: HomeAssistant, freezer: FrozenDateTimeFactory, vacuum: str, area: str | None = None) -> None:
    """A cleaning of 20 minutes, its area sensor saying what it covered as it docks"""
    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 1200)
    await set_state(hass, vacuum, "returning")
    if area is not None:
        hass.states.async_set("sensor.bruno_cleaning_area", area, {"unit_of_measurement": "m²"})
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)


@pytest.mark.end_summary
async def test_end_as_it_comes_tells_a_vacuums_time_and_area(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Jill's cleaning of 18/12, as Roborock's Cleaning area reported it, with no energy meter to tell of (#121)"""
    device_id, vacuum = add_vacuum(hass)
    add_sensor(hass, device_id, "sensor", "cleaning_area", None, "m²", translation_key="cleaning_area")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id)
    await clean(hass, freezer, vacuum, "50")
    assert calls[-1].data["message"] == "Bruno is finished\n⏱ 20 min · 📐 50 m²"
    # read out by a voice assistant, as Alexa, without the summary, which is no use heard
    assert calls[-1].data["spoken_message"] == "Bruno is finished"


@pytest.mark.end_summary
async def test_area_in_the_unit_system_of_home_assistant(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

    hass.config.units = US_CUSTOMARY_SYSTEM
    device_id, vacuum = add_vacuum(hass)
    add_sensor(hass, device_id, "sensor", "cleaning_area", None, "m²", translation_key="cleaning_area")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id)
    await clean(hass, freezer, vacuum, "50")
    assert calls[-1].data["message"] == "Bruno is finished\n⏱ 20 min · 📐 538 ft²"


@pytest.mark.end_summary
@pytest.mark.parametrize("area", ["unavailable", "none"])
async def test_area_unknown_is_left_out(hass: HomeAssistant, freezer: FrozenDateTimeFactory, area: str) -> None:
    device_id, vacuum = add_vacuum(hass)
    add_sensor(hass, device_id, "sensor", "cleaning_area", None, "m²", translation_key="cleaning_area")
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id)
    await clean(hass, freezer, vacuum, area)
    assert calls[-1].data["message"] == "Bruno is finished\n⏱ 20 min"


@pytest.mark.end_summary
async def test_end_as_it_comes_tells_what_a_wash_used(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    hass.config.currency = "EUR"
    add_plug(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    with priced(hass, {"type": "grid", "number_energy_price": 0.25, "entity_energy_price": None}):
        await setup_power_watcher(hass, grace_period=120)
        await wash(hass, freezer, 0.74)
    assert calls[-1].data["message"] == "Washer is finished\n⏱ 50 min · ⚡ 0.74 kWh · 💰 €0.19"
    assert calls[-1].data["spoken_message"] == "Washer is finished"


async def test_no_spoken_message_where_there_is_no_summary(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The end message as it was before the summary, or as changed, said the same everywhere"""
    device_id, vacuum = add_vacuum(hass)
    calls = mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    await setup_vacuum(hass, device_id)
    await clean(hass, freezer, vacuum, "50")
    assert calls[-1].data["message"] == "Bruno is finished"
    assert "spoken_message" not in calls[-1].data


async def unmetered_wash(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A wash of 50 minutes on a plug with no energy meter"""
    await set_state(hass, POWER, "1800")
    await tick(hass, freezer, 50 * 60)
    await set_state(hass, POWER, "0")
    await tick(hass, freezer, 120)


@pytest.mark.end_summary
async def test_end_as_it_comes_in_another_language(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    hass.config.language = "de"
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    await setup_power_watcher(hass, grace_period=120)
    await unmetered_wash(hass, freezer)
    assert calls[-1].data["message"] == "Washer ist fertig\n⏱ 50 Min."


async def test_part_of_a_line_with_nothing_to_say_is_left_out(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Each part of a line the user wrote, between separators, goes with its emoji, the rest of the line kept"""
    calls = mock_supernotify(hass)
    hass.states.async_set(POWER, "0", {"unit_of_measurement": "W"})
    await setup_power_watcher(hass, grace_period=120, end_message="Done · ⏱ {duration} · ⚡ {energy} · 💰 {cost}")
    await unmetered_wash(hass, freezer)
    assert calls[-1].data["message"] == "Done · ⏱ 50 min"


def test_area_kept_through_a_restart() -> None:
    totals = CycleTotals(duration=timedelta(minutes=47), area=50.0)
    assert _kept_totals(_totals_kept(totals)) == totals
    # kept by a version from before the area was
    assert _kept_totals({"duration": 60.0}).area is None
