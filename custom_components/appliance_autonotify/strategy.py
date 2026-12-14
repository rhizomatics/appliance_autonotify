"""The appliance dashboard, offered under Community dashboards: a dashboard strategy, frontend code that builds a tab
for each appliance each time the dashboard opens, so that nothing is ever written to a dashboard of the user's"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_TYPE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .compat import DASHBOARD_STRATEGIES, vol
from .const import CONF_MAINTENANCE, DOMAIN
from .dashboards import appliance_entries, appliance_name, appliance_tab
from .device import source_device

if TYPE_CHECKING:
    from homeassistant.components.websocket_api import ActiveConnection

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
    # the version in the URL has a browser fetch it again after an upgrade
    integration = await async_get_integration(hass, DOMAIN)
    add_extra_js_url(hass, f"{STRATEGY_URL}?v={integration.version}")


def appliances(hass: HomeAssistant) -> dict[str, Any]:
    """What the strategy builds its tabs from: each appliance, with the device it's watched through and the device of
    its own linked to it, and the maintenance list they share"""
    devices = dr.async_get(hass)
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
        })
    maintenance = er.async_get(hass).async_get_entity_id("todo", DOMAIN, "maintenance")
    return {"appliances": found, "maintenance_entity": maintenance}


@websocket_api.websocket_command({vol.Required("type"): WS_APPLIANCES})
@callback
def ws_appliances(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """For any user, since the dashboard is for the household: only names and devices the frontend already has"""
    connection.send_result(msg["id"], appliances(hass))
