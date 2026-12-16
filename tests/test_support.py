"""How well each appliance is supported, shown on its device, with an appliance not yet seen to work, or through an
integration not known here at all, traced through its first cycles and asked about"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir

from custom_components.appliance_autonotify.const import DOMAIN, VACUUM_SETTLE
from custom_components.appliance_autonotify.trace import async_ask_feedback, feedback_issue_id
from tests.ha_testing import MockConfigEntry

from .conftest import add_appliance, mock_supernotify, placeholders, setup_watcher
from .test_lg_thinq import DISHWASHER_ID, thinq_device
from .test_samsung import setup_appliance
from .test_vacuum import add_running, add_sensor, add_vacuum, advance, setup_vacuum
from .test_watcher import set_state, setup_power_watcher

if TYPE_CHECKING:
    from freezegun.api import FrozenDateTimeFactory
    from homeassistant.core import HomeAssistant


def support(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_support")
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes["options"] == ["supported", "partial", "best_effort"]
    return state.state


async def test_appliance_of_a_known_integration_is_supported(hass: HomeAssistant) -> None:
    entry = await setup_watcher(hass, add_appliance(hass))
    assert support(hass, entry) == "supported"
    assert entry.runtime_data.trace is None


async def test_appliance_of_a_type_not_yet_seen_to_work_is_partly_supported(hass: HomeAssistant) -> None:
    dishes = thinq_device(hass, DISHWASHER_ID, "Lavastoviglie", "DF425HSS (DEVICE_DISH_WASHER)")
    hass.states.async_set(dishes["current_state"], "power_off")
    entry = await setup_appliance(hass, dishes["device_id"])
    assert support(hass, entry) == "partial"
    assert entry.runtime_data.trace is not None


async def test_power_monitored_appliance_is_supported(hass: HomeAssistant) -> None:
    entry = await setup_power_watcher(hass)
    assert support(hass, entry) == "supported"


async def test_vacuum_of_an_integration_seen_to_work_is_supported(hass: HomeAssistant) -> None:
    """A Roborock with what its vacuums are expected to have: Cleaning, its own progress and a sensor of faults"""
    device_id, vacuum = add_vacuum(hass, platform="roborock")
    add_running(hass, device_id, "in_cleaning")
    add_sensor(hass, device_id, "sensor", "cleaning_progress", None, "%", translation_key="clean_percent")
    add_sensor(hass, device_id, "sensor", "vacuum_error", "enum", translation_key="vacuum_error")
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)
    assert support(hass, entry) == "supported"
    assert entry.runtime_data.trace is None


async def test_vacuum_without_what_its_integration_expects_is_known_with_gaps(hass: HomeAssistant) -> None:
    """A Roborock Q7 or Q10, with none of Cleaning, its own progress or sensors of faults, so traced through its first
    cycles, without being listed as a model of its own (#116)"""
    device_id, vacuum = add_vacuum(hass, platform="roborock")
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)
    assert support(hass, entry) == "partial"
    assert entry.runtime_data.trace is not None


async def test_vacuum_of_an_integration_not_known_is_best_effort(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """As the Narwal of #107: traced through its first cycles, and asked about once one is over, as an integration not
    known here rather than one new here"""
    device_id, vacuum = add_vacuum(hass, platform="narwal")
    mock_supernotify(hass)
    hass.states.async_set(vacuum, "docked")
    entry = await setup_vacuum(hass, device_id)
    assert support(hass, entry) == "best_effort"
    trace = entry.runtime_data.trace
    assert trace is not None

    await set_state(hass, vacuum, "cleaning")
    await advance(hass, freezer, 600)
    await set_state(hass, vacuum, "returning")
    await set_state(hass, vacuum, "docked")
    await advance(hass, freezer, VACUUM_SETTLE)
    assert [event["to"] for event in trace.events if event["role"] == "vacuum"] == ["cleaning", "returning", "docked"]
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"beta_feedback_{entry.entry_id}")
    assert issue is not None
    assert issue.translation_key == "best_effort_feedback"
    assert issue.translation_placeholders == {"name": "Bruno", "integration": "narwal"}


async def test_power_monitored_appliance_settings_say_what_it_goes_by(hass: HomeAssistant) -> None:
    entry = await setup_power_watcher(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert placeholders(result)["about"].startswith("**Washer**: Supported\n- Running while *")


async def test_roborock_as_seen_to_work_is_supported_and_not_asked_about(hass: HomeAssistant) -> None:
    """A roborock.vacuum.ss07, the Roborock seen to work, with its own progress and status but neither Cleaning nor
    sensors of faults, was taken as known with gaps by 1.5.0, traced and asked how it did. It's supported, and the
    repair asking is removed as it starts (#116)"""
    device_id, vacuum = add_vacuum(hass, platform="roborock")
    add_sensor(hass, device_id, "sensor", "cleaning_progress", None, "%", translation_key="clean_percent")
    add_sensor(hass, device_id, "sensor", "status", "enum", translation_key="status")
    add_sensor(hass, device_id, "switch", "dust_collection", None, translation_key="dust_collection")
    hass.states.async_set(vacuum, "docked")
    entry = MockConfigEntry(
        domain=DOMAIN, title="Jill", unique_id=device_id, data={"device_id": device_id, "type": "vacuum"}
    )
    entry.add_to_hass(hass)
    async_ask_feedback(hass, entry.entry_id, "Jill", "Roborock", None)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert support(hass, entry) == "supported"
    assert entry.runtime_data.trace is None
    assert ir.async_get(hass).async_get_issue(DOMAIN, feedback_issue_id(entry.entry_id)) is None
