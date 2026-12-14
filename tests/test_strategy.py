"""The appliance dashboard: served to the frontend, and told what appliances there are. The strategy itself is
JavaScript, so it isn't tested here."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import patch

from homeassistant.components import websocket_api
from homeassistant.components.http import HomeAssistantHTTP
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component

from custom_components.appliance_autonotify import strategy
from custom_components.appliance_autonotify.compat import LINKED_DEVICES
from custom_components.appliance_autonotify.const import DOMAIN
from custom_components.appliance_autonotify.strategy import STRATEGY_JS, STRATEGY_URL, ws_appliances
from tests.ha_testing import MockConfigEntry, WebSocketGenerator

from .conftest import add_appliance, setup_watcher

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


async def test_strategy_is_served_and_loaded_with_the_frontend(hass: HomeAssistant) -> None:
    hass.config.components.add("frontend")
    with (
        patch.object(strategy, "DASHBOARD_STRATEGIES", True),
        patch.object(HomeAssistantHTTP, "async_register_static_paths") as register,
        patch.object(strategy, "add_extra_js_url") as add_extra_js_url,
        patch.object(websocket_api, "async_register_command") as register_command,
    ):
        hass.http = HomeAssistantHTTP.__new__(HomeAssistantHTTP)
        assert await async_setup_component(hass, DOMAIN, {})
    (paths,) = register.call_args.args
    assert [(p.url_path, p.path) for p in paths] == [(STRATEGY_URL, str(STRATEGY_JS))]
    assert STRATEGY_JS.is_file()
    # with the version, so a browser fetches it again after an upgrade
    (url,) = add_extra_js_url.call_args.args[1:]
    assert url.startswith(f"{STRATEGY_URL}?v=")
    assert register_command.call_args.args[1] is ws_appliances


async def test_no_strategy_without_the_frontend(hass: HomeAssistant) -> None:
    with patch.object(strategy, "DASHBOARD_STRATEGIES", True), patch.object(strategy, "add_extra_js_url") as add:
        assert await async_setup_component(hass, DOMAIN, {})
    add.assert_not_called()


async def test_no_strategy_before_its_title_and_icon_are_filled_in(hass: HomeAssistant) -> None:
    hass.config.components.add("frontend")
    with patch.object(strategy, "DASHBOARD_STRATEGIES", False), patch.object(strategy, "add_extra_js_url") as add:
        assert await async_setup_component(hass, DOMAIN, {})
    add.assert_not_called()


async def test_appliances_are_listed_for_the_strategy(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    washer_appliance = add_appliance(hass, name="Washer", ha_id="BOSCH-2")
    washer = await setup_watcher(hass, washer_appliance, {"maintenance": True})
    dishwasher_appliance = add_appliance(hass)
    dishwasher = await setup_watcher(hass, dishwasher_appliance)
    # neither automatic discovery nor an appliance that's switched off has a tab
    MockConfigEntry(domain=DOMAIN, data={"type": "discovery"}, disabled_by=None).add_to_hass(hass)
    MockConfigEntry(
        domain=DOMAIN, title="Oven", data={"device_id": "gone"}, disabled_by=ConfigEntryDisabler.USER
    ).add_to_hass(hass)
    websocket_api.async_register_command(hass, ws_appliances)
    client = await hass_ws_client(hass)

    await client.send_json({"id": 1, "type": f"{DOMAIN}/appliances"})
    response = await client.receive_json()
    assert response["success"]
    found = response["result"]
    own = {
        entry.entry_id: [d.id for d in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)]
        for entry in (dishwasher, washer)
    }
    assert found == {
        "appliances": [
            {
                "entry_id": dishwasher.entry_id,
                "name": "Dishwasher",
                "path": dishwasher.entry_id.lower(),
                "type": None,
                "icon": "mdi:dishwasher",
                "device_id": dishwasher_appliance.device_id,
                "own_device_ids": own[dishwasher.entry_id],
                "maintenance": False,
            },
            {
                "entry_id": washer.entry_id,
                "name": "Washer",
                "path": washer.entry_id.lower(),
                "type": None,
                "icon": "mdi:washing-machine",
                "device_id": washer_appliance.device_id,
                "own_device_ids": own[washer.entry_id],
                "maintenance": True,
            },
        ],
        "maintenance_entity": None,
    }
    # the device of its own, linked to the appliance's, where devices are linked
    assert bool(own[dishwasher.entry_id]) is LINKED_DEVICES
