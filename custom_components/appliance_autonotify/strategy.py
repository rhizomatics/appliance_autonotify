"""The appliance dashboard, offered under Community dashboards: a dashboard strategy, frontend code that builds a tab
for each appliance each time the dashboard opens, so that nothing is ever written to a dashboard of the user's"""

from __future__ import annotations

import hashlib
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import CONF_TYPE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .compat import DASHBOARD_STRATEGIES, vol
from .const import (
    CARD_DREAME,
    CARD_ELECTROMENAGER,
    CAVITY_TEMPERATURE_KEY,
    CONF_MAINTENANCE,
    CUSTOM_CARDS,
    DOMAIN,
    DREAME_PLATFORM,
    ELAPSED_TIME_KEY,
    ELECTROMENAGER_CARDS,
    ELECTROMENAGER_VACUUM_CARD,
    FINISH_TIME_KEY,
    LOVELACE_DOMAIN,
    PROGRAM_KEYS,
    PROGRESS_KEY,
    REMAINING_TIME_KEY,
    STAGE_KEY,
    TARGET_TEMPERATURE_KEY,
    TOTAL_TIME_KEY,
    TYPE_OVEN,
    TYPE_POWER,
    TYPE_VACUUM,
    UNLOAD_CARD_TYPES,
    VACUUM_AREA_KEYS,
    VACUUM_CLEANING_TIME_KEYS,
    VACUUM_MAP_KEYS,
    VACUUM_ROOM_KEYS,
    VACUUM_STATUS_KEYS,
)
from .dashboards import appliance_entries, appliance_name, appliance_tab
from .device import appliance_entities, source_device
from .totals import energy_entity_id, energy_price

if TYPE_CHECKING:
    from collections.abc import Iterable

    from homeassistant.components.websocket_api import ActiveConnection
    from homeassistant.config_entries import ConfigEntry

STRATEGY_JS = Path(__file__).parent / "frontend" / "appliance-autonotify-dashboard.js"
STRATEGY_URL = f"/{DOMAIN}/appliance-autonotify-dashboard.js"
WS_APPLIANCES = f"{DOMAIN}/appliances"


async def async_register_strategy(hass: HomeAssistant) -> None:
    """Serve the strategy and load it into every frontend, once for the life of the process, since a route can't be
    removed, and only where there's a frontend to show it in, from the release that fills in its title and icon"""
    if not DASHBOARD_STRATEGIES or "frontend" not in hass.config.components:
        return
    websocket_api.async_register_command(hass, ws_appliances)
    await hass.http.async_register_static_paths([StaticPathConfig(STRATEGY_URL, str(STRATEGY_JS), cache_headers=True)])
    # what it holds in the URL, so a browser fetches it again whenever it changes, betas of one version included, which
    # share its version number
    digest = hashlib.sha256(await hass.async_add_executor_job(STRATEGY_JS.read_bytes)).hexdigest()[:12]
    add_extra_js_url(hass, f"{STRATEGY_URL}?v={digest}")


async def installed_cards(hass: HomeAssistant) -> list[str]:
    """Which of the cards the dashboard makes use of are installed, by their being loaded as dashboard resources, which
    is how the Marketplace installs them"""
    resources = getattr(hass.data.get(LOVELACE_DOMAIN), "resources", None)
    if resources is None:
        return []
    try:
        await resources.async_get_info()
        urls = [str(item.get("url") or "") for item in resources.async_items() or []]
    except HomeAssistantError:
        return []
    files = {PurePosixPath(urlparse(url).path).name for url in urls}
    return [card for card, file in CUSTOM_CARDS.items() if file in files]


def _keyed(entities: Iterable[er.RegistryEntry], domain: str, keys: tuple[str, ...]) -> str | None:
    """The entity of a domain with one of these translation keys"""
    return next((e.entity_id for e in entities if e.domain == domain and e.translation_key in keys), None)


def _battery(entities: Iterable[er.RegistryEntry]) -> str | None:
    return next(
        (
            e.entity_id
            for e in entities
            if e.domain == "sensor" and (e.device_class or e.original_device_class) == SensorDeviceClass.BATTERY
        ),
        None,
    )


def badges(hass: HomeAssistant, entry: ConfigEntry) -> list[str]:
    """What the appliance is doing, at the top of its tab, as near the same for every appliance as there's something
    of its to show: for a robot vacuum, itself, its status, battery, cleaning mode, cleaning time, the area cleaned, its
    progress and the room it's in; for others, their state, stage, battery, program, time taken, progress and when
    they'll finish; and for one known by its power, the power, its plug and the energy it has used"""
    watcher = getattr(entry, "runtime_data", None)
    source = source_device(hass, entry)
    if watcher is None or source is None:
        return []
    entities = [e for e in appliance_entities(er.async_get(hass), source.id) if not e.disabled]
    ids: dict[str, str] = getattr(watcher, "entity_ids", {})
    program = next((ids[key] for key in PROGRAM_KEYS if key in ids), None)
    kind = entry.data.get(CONF_TYPE)
    if kind == TYPE_POWER:
        found = [
            getattr(watcher, "power_entity_id", None),
            getattr(watcher, "switch_entity_id", None),
            _battery(entities),
            energy_entity_id(hass, source.id),
        ]
    elif kind == TYPE_VACUUM:
        found = [
            watcher.cycle_entity_id,
            ids.get(STAGE_KEY),
            _battery(entities),
            program,
            _keyed(entities, "sensor", VACUUM_CLEANING_TIME_KEYS),
            _keyed(entities, "sensor", VACUUM_AREA_KEYS),
            ids.get(PROGRESS_KEY),
            _keyed(entities, "sensor", VACUUM_ROOM_KEYS),
        ]
    else:
        found = [
            watcher.cycle_entity_id,
            ids.get(STAGE_KEY),
            _battery(entities),
            program,
            ids.get(ELAPSED_TIME_KEY) or ids.get(TOTAL_TIME_KEY),
            ids.get(PROGRESS_KEY),
            ids.get(FINISH_TIME_KEY) or ids.get(REMAINING_TIME_KEY),
        ]
    # each once, the stage of some being the state itself
    return list(dict.fromkeys(entity_id for entity_id in found if entity_id))


def vacuum_card(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, str] | None:
    """A robot vacuum for its main card: the vacuum and its battery, and its map, a camera or an image, which the
    dashboard leaves out, as a map can't be relied on to be drawn"""
    watcher = getattr(entry, "runtime_data", None)
    source = source_device(hass, entry)
    if entry.data.get(CONF_TYPE) != TYPE_VACUUM or watcher is None or source is None or not watcher.cycle_entity_id:
        return None
    entities = [e for e in appliance_entities(er.async_get(hass), source.id) if not e.disabled]
    card = {
        "entity": watcher.cycle_entity_id,
        "battery": _battery(entities),
        "camera": next((e.entity_id for e in entities if e.domain == "camera"), None),
        "map": _keyed(entities, "image", VACUUM_MAP_KEYS),
    }
    return {key: value for key, value in card.items() if value}


def main_card(
    hass: HomeAssistant, entry: ConfigEntry, cards: list[str], price: float | None = None
) -> dict[str, Any] | None:
    """A card made for the appliance's integration or its type, where one is installed: the card config, and the
    entities it shows, so they aren't shown again. The Animated Appliance cards come first, for a robot vacuum and for
    a washer, dryer, washer-dryer, dishwasher or oven, from its power or from its integration; without them, a Dreame
    vacuum has the Dreame card"""
    watcher = getattr(entry, "runtime_data", None)
    source = source_device(hass, entry)
    if watcher is None or source is None:
        return None
    platform = getattr(watcher, "platform", None)
    kind = entry.data.get(CONF_TYPE)
    appliance_type = getattr(watcher, "appliance_type", None)
    entities = [e for e in appliance_entities(er.async_get(hass), source.id) if not e.disabled]
    if kind == TYPE_VACUUM and CARD_ELECTROMENAGER in cards and watcher.cycle_entity_id:
        # in its compact layout, the size and style of the other appliances' cards, with no map, as every tab has none
        card = {
            "type": f"custom:{ELECTROMENAGER_VACUUM_CARD}",
            "name": appliance_name(entry),
            "entity": watcher.cycle_entity_id,
            "layout": "compact",
            "entity_battery": _battery(entities),
            "entity_status": _keyed(entities, "sensor", VACUUM_STATUS_KEYS),
            "entity_time": _keyed(entities, "sensor", VACUUM_CLEANING_TIME_KEYS),
            "entity_area": _keyed(entities, "sensor", VACUUM_AREA_KEYS),
        }
        config: dict[str, Any] = {key: value for key, value in card.items() if value}
        return {"config": config, "shown": [value for key, value in config.items() if key.startswith("entity")]}
    if kind == TYPE_VACUUM and platform == DREAME_PLATFORM and CARD_DREAME in cards and watcher.cycle_entity_id:
        # its map found by the card, the vacuum's own live map camera
        cameras = [e.entity_id for e in entities if e.domain == "camera"]
        return {
            "config": {"type": f"custom:{CARD_DREAME}", "entity": watcher.cycle_entity_id},
            "shown": [watcher.cycle_entity_id, *cameras],
        }
    if (
        kind == TYPE_POWER
        and (element := ELECTROMENAGER_CARDS.get(appliance_type or ""))
        and CARD_ELECTROMENAGER in cards
    ):
        card = {
            "type": f"custom:{element}",
            "name": appliance_name(entry),
            "power": getattr(watcher, "power_entity_id", None),
            "energy": energy_entity_id(hass, source.id),
            "switch": getattr(watcher, "switch_entity_id", None),
            # the grid price set on the Energy dashboard, as the end notification's cost
            "price_per_kwh": price,
        } | _cycle_entities(hass, entry, appliance_type)
        config = {key: value for key, value in card.items() if value}
        # today's energy, from the statistics of the plug's meter, which adds up all it has ever used, or else of its
        # power, and between cycles, what the last one came to
        config |= {"energy_period": "day", "last_cycle": True}
        shown = ("power", "energy", "switch", "entity", "unload_entity")
        return {"config": config, "shown": [config[key] for key in shown if key in config]}
    if (
        kind != TYPE_VACUUM
        and (element := ELECTROMENAGER_CARDS.get(appliance_type or ""))
        and CARD_ELECTROMENAGER in cards
    ):
        return _animated_card(hass, entry, element, appliance_type == TYPE_OVEN, source.id, price)
    return None


def _cycle_entities(hass: HomeAssistant, entry: ConfigEntry, appliance_type: str | None) -> dict[str, str | None]:
    """For the cards with something to unload, a washer's, dryer's, washer-dryer's or dishwasher's, the appliance's
    Running as whether it's running, and To unload, which the card's tap switches off, the same as Finished on a
    phone. The card would find both itself on the same device, but they're given, as the card's own lookup is newer"""
    if appliance_type not in UNLOAD_CARD_TYPES:
        return {}
    entities = er.async_get(hass)
    running = entities.async_get_entity_id("binary_sensor", DOMAIN, f"{entry.entry_id}_running")
    to_unload = entities.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_to_unload")
    return {"entity": running, "unload_entity": to_unload} if running else {"unload_entity": to_unload}


def _animated_card(
    hass: HomeAssistant, entry: ConfigEntry, element: str, oven: bool, device_id: str, price: float | None
) -> dict[str, Any]:
    """The Animated Appliance card of an appliance that reports its cycle through its integration, as a Home Connect
    dishwasher does: its state, which the card reads as running, finished or idle, and what it knows of the cycle, an
    oven its temperature where an appliance with a drum has its progress"""
    watcher = entry.runtime_data
    ids: dict[str, str] = watcher.entity_ids
    energy = energy_entity_id(hass, device_id)
    card = (
        {
            "type": f"custom:{element}",
            "name": appliance_name(entry),
            "entity": watcher.cycle_entity_id,
        }
        | _cycle_entities(hass, entry, None if oven else watcher.appliance_type)
        | {
            # shown by the card as Home Assistant shows it, the program's name rather than its key
            "program": next((ids[key] for key in PROGRAM_KEYS if key in ids), None),
            "remaining": ids.get(FINISH_TIME_KEY) or ids.get(REMAINING_TIME_KEY),
            "energy": energy,
            "price_per_kwh": price if energy else None,
            "energy_period": "day" if energy else None,
        }
    )
    if oven:
        card |= {"temperature": ids.get(CAVITY_TEMPERATURE_KEY), "target_temperature": ids.get(TARGET_TEMPERATURE_KEY)}
    else:
        card["progress"] = ids.get(PROGRESS_KEY)
    config = {key: value for key, value in card.items() if value}
    # its state too, which the card shows as running, finished or idle where it's given Running in its place
    shown = (
        "state",
        "entity",
        "unload_entity",
        "program",
        "remaining",
        "energy",
        "progress",
        "temperature",
        "target_temperature",
    )
    found = {**config, "state": watcher.cycle_entity_id}
    return {"config": config, "shown": list(dict.fromkeys(found[key] for key in shown if found.get(key)))}


async def appliances(hass: HomeAssistant) -> dict[str, Any]:
    """What the strategy builds its tabs from: each appliance, with the device it's watched through and the device of
    its own linked to it, what it's doing for its badges, its own card where one's installed, and the maintenance list
    they share, with the cards installed that it can make use of"""
    devices = dr.async_get(hass)
    cards = await installed_cards(hass)
    price = await energy_price(hass) if CARD_ELECTROMENAGER in cards else None
    found: list[dict[str, Any]] = []
    for entry in appliance_entries(hass):
        source = source_device(hass, entry)
        own = [device.id for device in dr.async_entries_for_config_entry(devices, entry.entry_id)]
        found.append({
            "entry_id": entry.entry_id,
            "name": appliance_name(entry),
            "path": appliance_tab(entry.entry_id),
            "type": entry.data.get(CONF_TYPE),
            "icon": getattr(getattr(entry, "runtime_data", None), "icon", None),
            "device_id": source.id if source is not None else None,
            "own_device_ids": own,
            "maintenance": bool(entry.options.get(CONF_MAINTENANCE)),
            "badges": badges(hass, entry),
            "vacuum": vacuum_card(hass, entry),
            "card": main_card(hass, entry, cards, price),
        })
    maintenance = er.async_get(hass).async_get_entity_id("todo", DOMAIN, "maintenance")
    return {"appliances": found, "maintenance_entity": maintenance, "cards": cards}


@websocket_api.websocket_command({vol.Required("type"): WS_APPLIANCES})
@websocket_api.async_response
async def ws_appliances(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """For any user, since the dashboard is for the household: only names, devices and entities the frontend already
    has"""
    connection.send_result(msg["id"], await appliances(hass))
