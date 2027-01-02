"""The parts of Supernotify used, all through its actions and entities so there's no import dependency"""

from __future__ import annotations

from typing import Any

from awesomeversion import AwesomeVersion, AwesomeVersionException
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.loader import IntegrationNotLoaded, async_get_loaded_integration

from .const import SUPERNOTIFY_DOMAIN

# the first Supernotify to take a `source`
SOURCE_SINCE = AwesomeVersion("2.22.0")
# the first whose `notify` takes a tracker
TRACKER_SINCE = AwesomeVersion("2.23.0")


@callback
def supernotify_available(hass: HomeAssistant) -> bool:
    return hass.services.has_service(SUPERNOTIFY_DOMAIN, "notify")


@callback
def live_actions_available(hass: HomeAssistant) -> bool:
    """Whether Supernotify has the live actions, from v2.21.0"""
    return hass.services.has_service(SUPERNOTIFY_DOMAIN, "live_start")


@callback
def source_available(hass: HomeAssistant) -> bool:
    """Whether Supernotify takes a `source`, from v2.22.0. Before that `live_start` refuses one, and `notify` would
    pass it on to the transports, so it's only sent to a version known to take it"""
    return _from(hass, SOURCE_SINCE)


@callback
def tracker_available(hass: HomeAssistant) -> bool:
    """Whether Supernotify's `notify` takes a `tracker_id`, from v2.23.0, to put a notification in place of the last"""
    return _from(hass, TRACKER_SINCE)


def _from(hass: HomeAssistant, since: AwesomeVersion) -> bool:
    """Whether the Supernotify loaded is that version or later, and not where it can't be compared"""
    try:
        version = async_get_loaded_integration(hass, SUPERNOTIFY_DOMAIN).version
        return version is not None and version >= since
    except IntegrationNotLoaded, AwesomeVersionException:
        return False


async def _enquire(hass: HomeAssistant, action: str, context: Context) -> dict[str, Any]:
    response = await hass.services.async_call(
        SUPERNOTIFY_DOMAIN, action, blocking=True, context=context, return_response=True
    )
    return dict(response) if response else {}


async def deliveries_by_transport(hass: HomeAssistant, context: Context | None = None) -> dict[str, list[str]]:
    """Delivery names for each transport, both those configured and those Supernotify set up itself"""
    # one context for both enquiries, where the caller has none of its own to pass on
    context = context or Context()
    by_transport: dict[str, list[str]] = {}
    # every delivery has a switch, the only place to find one Supernotify set up itself but that
    # Delivery Control has made explicit or scenario only, so is neither implicit nor configured
    for state in hass.states.async_all("switch"):
        if state.entity_id.startswith(f"switch.{SUPERNOTIFY_DOMAIN}_delivery_"):
            name, transport = state.attributes.get("name"), state.attributes.get("transport")
            if name and transport:
                by_transport.setdefault(transport, []).append(name)
    implicit = await _enquire(hass, "enquire_implicit_deliveries", context)
    for transport, names in implicit.items():
        known = by_transport.setdefault(transport, [])
        known.extend(name for name in names if name not in known)
    configured = (await _enquire(hass, "enquire_configuration", context)).get("delivery") or {}
    for name, delivery in configured.items():
        names = by_transport.setdefault(delivery.get("transport", name), [])
        if name not in names:
            names.append(name)
    return by_transport
