"""The title of an appliance's entry, as Settings lists it under Appliance AutoNotify"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from homeassistant.const import CONF_TYPE
from homeassistant.core import callback

from .const import BETA_LABEL, CONF_TITLE, TYPE_POWER
from .discovery import integration_name

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

    from .watcher import ApplianceWatcher

SEPARATOR: Final[str] = " - "


def entry_name(entry: ConfigEntry) -> str:
    """The appliance's name, from its entry's title, without the integration, and whether it's in beta, added after it"""
    if entry.title == entry.data.get(CONF_TITLE):
        return entry.title.rsplit(SEPARATOR, 1)[0]
    return entry.title


@callback
def async_describe(hass: HomeAssistant, entry: ConfigEntry, watcher: ApplianceWatcher) -> None:
    """An appliance watched through its own integration has no device of Appliance AutoNotify's listed under its
    entry in Settings, so its title says which integration it's watched through, as "Jill - Roborock", telling
    apart, say, Home Connect and Home Connect Local, and whether it's in beta, as "Washer - Miele (beta)", since it may
    have been set up without asking, till its type has been seen to work. Kept up with the appliance's name,
    unless the user has given it a title of their own. A power monitored appliance has its device listed, and its title
    is the name its notifications are sent with, so is left as it is"""
    if entry.data.get(CONF_TYPE) == TYPE_POWER or not watcher.platform:
        return
    given = entry.data.get(CONF_TITLE)
    if entry.title not in (watcher.name, given):
        return
    # as Home Assistant names the integration, which it has found by the time an appliance is set up, else its domain
    # until the next start
    title = f"{watcher.name}{SEPARATOR}{integration_name(hass, watcher.platform)}"
    if watcher.beta:
        title += BETA_LABEL
    if title != entry.title or title != given:
        hass.config_entries.async_update_entry(entry, title=title, data=entry.data | {CONF_TITLE: title})
