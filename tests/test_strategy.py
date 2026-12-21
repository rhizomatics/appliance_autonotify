"""The appliance dashboard: served to the frontend, and told what appliances there are. The strategy itself is
JavaScript, so it isn't tested here."""

from __future__ import annotations

import hashlib
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest
from homeassistant.components import websocket_api
from homeassistant.components.http import HomeAssistantHTTP
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.appliance_autonotify import strategy
from custom_components.appliance_autonotify.const import DOMAIN
from custom_components.appliance_autonotify.strategy import (
    STRATEGY_JS,
    STRATEGY_URL,
    badges,
    installed_cards,
    main_card,
    vacuum_card,
    ws_appliances,
)
from tests.ha_testing import MockConfigEntry, WebSocketGenerator

from .conftest import add_appliance, setup_watcher
from .test_vacuum import add_sensor, add_vacuum, setup_vacuum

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
    # with a hash of what it holds, so a browser fetches it again whenever it changes, even between two betas that
    # share a version number
    (url,) = add_extra_js_url.call_args.args[1:]
    assert url == f"{STRATEGY_URL}?v={hashlib.sha256(STRATEGY_JS.read_bytes()).hexdigest()[:12]}"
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
                # its state, program, progress and when it'll finish, as a robot vacuum has its own
                "badges": [
                    dishwasher_appliance.cycle,
                    dishwasher_appliance.program,
                    dishwasher_appliance.progress,
                    dishwasher_appliance.finish_time,
                ],
                "vacuum": None,
                "card": None,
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
                "badges": [
                    washer_appliance.cycle,
                    washer_appliance.program,
                    washer_appliance.progress,
                    washer_appliance.finish_time,
                ],
                "vacuum": None,
                "card": None,
            },
        ],
        "maintenance_entity": None,
        "cards": [],
    }
    # no device of their own, their entities being on the appliance's device, as for any appliance watched through its
    # own integration
    assert own == {dishwasher.entry_id: [], washer.entry_id: []}


async def test_vacuum_has_badges_and_a_main_card(hass: HomeAssistant) -> None:
    device_id, vacuum = add_vacuum(hass)
    # as Roborock has them
    status = add_sensor(hass, device_id, "sensor", "status", "enum", translation_key="status")
    battery = add_sensor(hass, device_id, "sensor", "battery", "battery", "%")
    mode = add_sensor(hass, device_id, "select", "cleaning_mode", None, translation_key="cleaning_mode")
    time = add_sensor(hass, device_id, "sensor", "cleaning_time", "duration", "min", translation_key="cleaning_time")
    area = add_sensor(hass, device_id, "sensor", "cleaning_area", None, "m²", translation_key="cleaning_area")
    progress = add_sensor(hass, device_id, "sensor", "clean_percent", None, "%", translation_key="clean_percent")
    room = add_sensor(hass, device_id, "sensor", "current_room", "enum", translation_key="current_room")
    picture = add_sensor(hass, device_id, "image", "map", None, translation_key="map")
    entry = await setup_vacuum(hass, device_id)

    assert badges(hass, entry) == [vacuum, status, battery, mode, time, area, progress, room]
    # its map only an image, which Vacuum Card can't stream
    assert vacuum_card(hass, entry) == {"entity": vacuum, "battery": battery, "map": picture}

    # or one it can
    camera = add_sensor(hass, device_id, "camera", "live_map", None)
    assert vacuum_card(hass, entry) == {"entity": vacuum, "battery": battery, "camera": camera, "map": picture}


async def test_power_monitored_appliance_has_its_power_for_badges(hass: HomeAssistant) -> None:
    plug = MockConfigEntry(domain="shelly")
    plug.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=plug.entry_id, identifiers={("shelly", "plug")})
    entities = er.async_get(hass)
    power = entities.async_get_or_create(
        "sensor", "shelly", "power", device_id=device.id, config_entry=plug, original_device_class="power"
    ).entity_id
    switch = entities.async_get_or_create("switch", "shelly", "relay", device_id=device.id, config_entry=plug).entity_id
    hass.states.async_set(power, "0", {"device_class": "power", "unit_of_measurement": "W"})
    hass.states.async_set(switch, "on")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Tumble Dryer",
        data={"type": "power"},
        options={"power_entity": power, "switch_entity": switch},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert badges(hass, entry) == [power, switch]
    assert vacuum_card(hass, entry) is None

    # nor any for an appliance that isn't running
    stopped = MockConfigEntry(domain=DOMAIN, title="Iron", data={"type": "power"}, options={"power_entity": power})
    stopped.add_to_hass(hass)
    assert badges(hass, stopped) == []


async def test_vacuum_card_is_found_installed(hass: HomeAssistant) -> None:
    items = [{"url": "/local/community/button-card/button-card.js?v=1"}]

    async def async_get_info() -> dict[str, int]:
        return {"resources": len(items)}

    hass.data["lovelace"] = SimpleNamespace(
        resources=SimpleNamespace(async_get_info=async_get_info, async_items=lambda: items)
    )
    assert await installed_cards(hass) == []
    # as the Marketplace installs it
    items.append({"url": "/local/community/vacuum-card/vacuum-card.js?v=2612912952120"})
    assert await installed_cards(hass) == ["vacuum-card"]
    # each by its file, not by its element name, which other cards may use too
    items.extend(
        {"url": f"/hacsfiles/{name}/{name}.js"}
        for name in (
            "dreame-vacuum-map-card",
            "ha-appliance-electromenager-cards",
            # Sr-0w/lovelace-dishwasher-card, also custom:dishwasher-card, which isn't one of them
            "dishwasher-card",
        )
    )
    assert await installed_cards(hass) == [
        "vacuum-card",
        "dreame-vacuum-map-card",
        "electromenager-cards",
    ]

    async def unreadable() -> dict[str, int]:
        raise HomeAssistantError

    hass.data["lovelace"].resources.async_get_info = unreadable
    assert await installed_cards(hass) == []
    del hass.data["lovelace"]
    assert await installed_cards(hass) == []


ALL_CARDS = [
    "vacuum-card",
    "dreame-vacuum-map-card",
    "electromenager-cards",
]


async def test_vacuum_has_the_animated_card_first(hass: HomeAssistant) -> None:
    """As every other appliance has, so the tabs look and work alike, whatever the vacuum's integration"""
    device_id, vacuum = add_vacuum(hass, platform="dreame_vacuum")
    # as Roborock has them, and Dreame much the same
    status = add_sensor(hass, device_id, "sensor", "status", "enum", translation_key="status")
    battery = add_sensor(hass, device_id, "sensor", "battery", "battery", "%")
    time = add_sensor(hass, device_id, "sensor", "cleaning_time", "duration", "min", translation_key="cleaning_time")
    area = add_sensor(hass, device_id, "sensor", "cleaning_area", None, "m²", translation_key="cleaning_area")
    camera = add_sensor(hass, device_id, "camera", "map", None)
    entry = await setup_vacuum(hass, device_id)

    assert main_card(hass, entry, ALL_CARDS) == {
        "config": {
            "type": "custom:appliance-robot-vacuum-solo-card",
            "name": entry.title,
            "entity": vacuum,
            "layout": "compact",
            "entity_battery": battery,
            "entity_status": status,
            "entity_time": time,
            "entity_area": area,
        },
        # its map not shown at all, which the dashboard leaves out as a tile too
        "shown": [vacuum, battery, status, time, area],
    }
    found = vacuum_card(hass, entry)
    assert found is not None
    assert found["camera"] == camera

    # with only what every vacuum has
    plain_id, plain = add_vacuum(hass, name="Plain")
    plain_entry = await setup_vacuum(hass, plain_id)
    card = main_card(hass, plain_entry, ["electromenager-cards"])
    assert card is not None
    assert card["shown"] == [plain]


async def test_dreame_vacuum_has_its_own_card_without_the_animated_one(hass: HomeAssistant) -> None:
    device_id, vacuum = add_vacuum(hass, platform="dreame_vacuum")
    camera = add_sensor(hass, device_id, "camera", "map", None)
    entry = await setup_vacuum(hass, device_id)

    assert main_card(hass, entry, ["vacuum-card", "dreame-vacuum-map-card"]) == {
        "config": {"type": "custom:dreame-vacuum-map-card", "entity": vacuum},
        "shown": [vacuum, camera],
    }
    # Vacuum Card, as before, where it isn't installed
    assert main_card(hass, entry, ["vacuum-card"]) is None


async def test_other_vacuums_keep_vacuum_card_without_the_animated_one(hass: HomeAssistant) -> None:
    device_id, _ = add_vacuum(hass)
    entry = await setup_vacuum(hass, device_id)
    assert main_card(hass, entry, ["vacuum-card", "dreame-vacuum-map-card"]) is None


async def test_home_connect_appliances_have_an_animated_card(hass: HomeAssistant) -> None:
    """Integration appliances as the user's own Home Connect dishwasher and oven are: what they report, with no plug"""
    dishwasher_appliance = add_appliance(hass)
    dishwasher = await setup_watcher(hass, dishwasher_appliance)
    oven_appliance = add_appliance(hass, name="Oven", ha_id="BOSCH-3", oven=True)
    oven = await setup_watcher(hass, oven_appliance)

    assert main_card(hass, dishwasher, ALL_CARDS, price=0.25) == {
        "config": {
            "type": "custom:appliance-dishwasher-card",
            "name": "Dishwasher",
            # Appliance AutoNotify's own, on the dishwasher's device, rather than its operation state
            "entity": "binary_sensor.dishwasher_running",
            "unload_entity": "switch.dishwasher_to_unload",
            "program": dishwasher_appliance.program,
            "remaining": dishwasher_appliance.finish_time,
            "progress": dishwasher_appliance.progress,
        },
        # its operation state too, which the card shows through Running, so it's no badge above the card
        "shown": [
            dishwasher_appliance.cycle,
            "binary_sensor.dishwasher_running",
            "switch.dishwasher_to_unload",
            dishwasher_appliance.program,
            dishwasher_appliance.finish_time,
            dishwasher_appliance.progress,
        ],
    }
    # an oven has its temperature and what it's set to, and no progress, which the card doesn't take for an oven
    card = main_card(hass, oven, ALL_CARDS)
    assert card is not None
    assert card["config"] == {
        "type": "custom:appliance-oven-card",
        "name": "Oven",
        "entity": oven_appliance.cycle,
        "program": oven_appliance.program,
        "remaining": oven_appliance.finish_time,
        "temperature": oven_appliance.others["oven_current_cavity_temperature"],
        "target_temperature": oven_appliance.others["setpoint_temperature"],
    }
    # only where the cards are installed
    assert main_card(hass, dishwasher, ["vacuum-card"]) is None


async def test_integration_appliance_with_an_energy_meter(hass: HomeAssistant) -> None:
    appliance = add_appliance(hass)
    entry = await setup_watcher(hass, appliance)
    source = hass.config_entries.async_get_entry("hc_BOSCH-1")
    energy = (
        er
        .async_get(hass)
        .async_get_or_create(
            "sensor",
            "home_connect",
            "BOSCH-1-energy",
            device_id=appliance.device_id,
            config_entry=source,
            original_device_class="energy",
            capabilities={"state_class": "total_increasing"},
        )
        .entity_id
    )
    card = main_card(hass, entry, ALL_CARDS, price=0.25)
    assert card is not None
    assert card["config"]["energy"] == energy
    assert card["config"]["energy_period"] == "day"
    assert card["config"]["price_per_kwh"] == pytest.approx(0.25)


async def test_appliance_the_cards_dont_draw_has_none(hass: HomeAssistant) -> None:
    hood = await setup_watcher(hass, add_appliance(hass, name="Hood", ha_id="BOSCH-4"))
    assert main_card(hass, hood, ALL_CARDS) is None


def add_plug(hass: HomeAssistant) -> tuple[str, str, str]:
    """A smart plug with a power and energy sensor and a relay, as Shelly's, returning them"""
    plug = MockConfigEntry(domain="shelly")
    plug.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=plug.entry_id, identifiers={("shelly", "plug")})
    entities = er.async_get(hass)
    power = entities.async_get_or_create(
        "sensor", "shelly", "power", device_id=device.id, config_entry=plug, original_device_class="power"
    ).entity_id
    energy = entities.async_get_or_create(
        "sensor",
        "shelly",
        "energy",
        device_id=device.id,
        config_entry=plug,
        original_device_class="energy",
        capabilities={"state_class": "total_increasing"},
    ).entity_id
    switch = entities.async_get_or_create("switch", "shelly", "relay", device_id=device.id, config_entry=plug).entity_id
    hass.states.async_set(power, "0", {"device_class": "power", "unit_of_measurement": "W"})
    hass.states.async_set(switch, "on")
    return power, energy, switch


async def setup_power(hass: HomeAssistant, title: str, **options: str) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title=title, data={"type": "power"}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_power_monitored_appliance_has_an_animated_card(hass: HomeAssistant) -> None:
    power, energy, switch = add_plug(hass)
    dryer = await setup_power(hass, "Tumble Dryer", power_entity=power, switch_entity=switch)

    assert main_card(hass, dryer, ALL_CARDS, price=0.25) == {
        "config": {
            "type": "custom:appliance-dryer-card",
            "name": "Tumble Dryer",
            "power": power,
            "energy": energy,
            "switch": switch,
            "price_per_kwh": 0.25,
            # today's energy, not all the plug has ever used, and between cycles the last one
            "energy_period": "day",
            "last_cycle": True,
            # whether it's running and whether it's to be unloaded, as Appliance AutoNotify has them, the card's tap
            # turning To unload off, the same as Finished on a phone
            "entity": "binary_sensor.tumble_dryer_running",
            "unload_entity": "switch.tumble_dryer_to_unload",
        },
        "shown": [power, energy, switch, "binary_sensor.tumble_dryer_running", "switch.tumble_dryer_to_unload"],
    }
    assert main_card(hass, dryer, ["vacuum-card"]) is None
    # nor any for an appliance that isn't running
    stopped = MockConfigEntry(domain=DOMAIN, title="Dryer", data={"type": "power"}, options={"power_entity": power})
    stopped.add_to_hass(hass)
    assert main_card(hass, stopped, ALL_CARDS) is None


async def test_animated_card_only_for_appliances_it_draws(hass: HomeAssistant) -> None:
    power, _energy, _switch = add_plug(hass)
    # no switch chosen, so no power button
    washer = await setup_power(hass, "Washing Machine", power_entity=power)
    card = main_card(hass, washer, ALL_CARDS)
    assert card is not None
    assert card["config"]["type"] == "custom:appliance-washer-card"
    assert "switch" not in card["config"]
    # nor a cost, with no price set on the Energy dashboard
    assert "price_per_kwh" not in card["config"]
    # a kettle is one of its cards, but not one AutoNotify chooses one for
    kettle = await setup_power(hass, "Kettle", power_entity=power)
    assert main_card(hass, kettle, ALL_CARDS) is None


async def test_price_read_for_the_animated_cards(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    power, _energy, _switch = add_plug(hass)
    await setup_power(hass, "Tumble Dryer", power_entity=power)
    items = [{"url": "/hacsfiles/ha-appliance-electromenager-cards/ha-appliance-electromenager-cards.js"}]

    async def async_get_info() -> dict[str, int]:
        return {"resources": len(items)}

    hass.data["lovelace"] = SimpleNamespace(
        resources=SimpleNamespace(async_get_info=async_get_info, async_items=lambda: items)
    )
    websocket_api.async_register_command(hass, ws_appliances)
    client = await hass_ws_client(hass)
    with patch.object(strategy, "energy_price", return_value=0.3):
        await client.send_json({"id": 1, "type": f"{DOMAIN}/appliances"})
        response = await client.receive_json()
    assert response["result"]["appliances"][0]["card"]["config"]["price_per_kwh"] == pytest.approx(0.3)
