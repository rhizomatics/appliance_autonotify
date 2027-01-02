"""The native PrusaLink integration, with its printer state and print job entities."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.appliance_autonotify.const import CYCLE_SETTLE, DOMAIN, SUPPORT_SUPPORTED
from custom_components.appliance_autonotify.discovery import find_appliances
from tests.ha_testing import MockConfigEntry

from .conftest import mock_supernotify
from .test_watcher import pass_time, set_state

PRINTER_STATES = [
    "attention",
    "busy",
    "error",
    "finished",
    "idle",
    "paused",
    "printing",
    "ready",
    "stopped",
]


def prusalink_printer(hass: HomeAssistant, name: str = "Prusa MK4") -> dict[str, str]:
    source = MockConfigEntry(domain="prusalink")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id,
        identifiers={("prusalink", "prusa-mk4")},
        name=name,
        model="MK4",
    )
    registry = er.async_get(hass)
    found = {"device_id": device.id}
    for key, (domain, options) in {
        "printer_state": ("sensor", PRINTER_STATES),
        "progress": ("sensor", None),
        "print_finish": ("sensor", None),
        "filename": ("sensor", None),
    }.items():
        found[key] = registry.async_get_or_create(
            domain,
            "prusalink",
            f"prusa-mk4-{key}",
            suggested_object_id=f"{name.lower().replace(' ', '_')}_{key}",
            device_id=device.id,
            config_entry=source,
            translation_key=key,
            capabilities={"options": options} if options else None,
        ).entity_id
    return found


async def setup_printer(hass: HomeAssistant, device_id: str) -> MockConfigEntry:
    assert await async_setup_component(hass, "notify", {})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Prusa MK4",
        unique_id=device_id,
        data={"device_id": device_id},
        options={"notify_start": True},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_prusalink_is_discovered_and_watched(hass: HomeAssistant) -> None:
    printer = prusalink_printer(hass)
    hass.states.async_set(printer["printer_state"], "idle")
    hass.states.async_set(printer["progress"], "0")
    hass.states.async_set(printer["filename"], "calibration.gcode")

    [appliance] = find_appliances(hass)
    assert appliance.name == "Prusa MK4"
    assert appliance.platform == "prusalink"

    calls = mock_supernotify(hass)
    entry = await setup_printer(hass, printer["device_id"])
    watcher = entry.runtime_data
    assert watcher.appliance_type == "3d_printer"
    assert watcher.icon == "mdi:printer-3d"
    assert watcher.support == SUPPORT_SUPPORTED

    await set_state(hass, printer["printer_state"], "busy")
    await set_state(hass, printer["printer_state"], "idle")
    assert [call.data["message"] for call in calls] == []

    await set_state(hass, printer["printer_state"], "printing")
    assert [call.data["message"] for call in calls] == ["Prusa MK4 started"]
    assert calls[0].data["extra_data"]["notification_icon"] == "mdi:printer-3d"

    await set_state(hass, printer["progress"], "42")
    sent = len(calls)
    await set_state(hass, printer["printer_state"], "busy")
    assert [call.data["message"] for call in calls].count("Prusa MK4 started") == 1
    assert not any(
        call.data["message"] == "Prusa MK4 is finished"
        and "mobile_push_clear_notification" not in call.data.get("extra_data", {})
        for call in calls[sent:]
    )
    await set_state(hass, printer["printer_state"], "printing")
    await set_state(hass, printer["printer_state"], "paused")
    await set_state(hass, printer["printer_state"], "printing")
    assert [call.data["message"] for call in calls].count("Prusa MK4 started") == 1

    await set_state(hass, printer["printer_state"], "attention")
    sent = len(calls)
    await set_state(hass, printer["printer_state"], "error")
    assert not any(
        call.data["message"] == "Prusa MK4 is finished"
        and "mobile_push_clear_notification" not in call.data.get("extra_data", {})
        for call in calls[sent:]
    )
    sent = len(calls)
    await set_state(hass, printer["printer_state"], "idle")
    assert watcher.running is False
    assert not any(
        call.data["message"] == "Prusa MK4 is finished"
        and "mobile_push_clear_notification" not in call.data.get("extra_data", {})
        for call in calls[sent:]
    )

    await set_state(hass, printer["printer_state"], "printing")
    await set_state(hass, printer["progress"], "50")
    sent = len(calls)
    await set_state(hass, printer["printer_state"], "stopped")
    await pass_time(hass, CYCLE_SETTLE)
    assert not any(
        call.data["message"] == "Prusa MK4 is finished"
        and "mobile_push_clear_notification" not in call.data.get("extra_data", {})
        for call in calls[sent:]
    )

    await set_state(hass, printer["printer_state"], "printing")
    await set_state(hass, printer["printer_state"], "finished")
    await pass_time(hass, CYCLE_SETTLE)
    assert calls[-1].data["message"] == "Prusa MK4 is finished"
