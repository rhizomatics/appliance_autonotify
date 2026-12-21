"""The dashboards a notification can open when tapped, chosen from those there are so never a URL of anyone's making,
and the tabs of each that can be opened directly"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from homeassistant.const import CONF_TYPE
from homeassistant.exceptions import HomeAssistantError

from .const import (
    CONF_DASHBOARD,
    CONF_DASHBOARD_CHOSEN,
    CONF_DASHBOARD_TAB,
    DEFAULT_DASHBOARD,
    DEFAULT_DASHBOARD_TITLE,
    DOMAIN,
    LOVELACE_DOMAIN,
    STRATEGY,
    SUPERNOTIFY_CARDS_STRATEGY,
    SUPERNOTIFY_CARDS_TAB,
    SUPERNOTIFY_CARDS_TAB_TITLE,
    TAB_SEPARATOR,
    TYPE_DISCOVERY,
)
from .title import entry_name
from .words import name_type

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

# a tab of a dashboard to open, by the dashboard's path and the tab's, None for its first
type Target = tuple[str, str | None]


def _titles(hass: HomeAssistant) -> dict[str, str]:
    """The title of each dashboard as it's given, by the path it's found at"""
    found: dict[str, str] = {}
    for url_path, dashboard in getattr(hass.data.get(LOVELACE_DOMAIN), "dashboards", {}).items():
        if url_path is None:
            found[DEFAULT_DASHBOARD] = DEFAULT_DASHBOARD_TITLE
        else:
            found[url_path] = (getattr(dashboard, "config", None) or {}).get("title") or url_path
    return found


def dashboards(hass: HomeAssistant) -> dict[str, str]:
    """The title of each dashboard, by the path it's found at, those that would look the same in a list told apart by
    their paths"""
    found = _titles(hass)
    titles = [title.lower() for title in found.values()]
    found = {path: f"{title} ({path})" if titles.count(title.lower()) > 1 else title for path, title in found.items()}
    return dict(sorted(found.items(), key=lambda item: item[1].lower()))


def _plain(text: str) -> str:
    """Letters and digits alone, so "Dish Washer", "dishwasher" and the path `dashboard-dish-washer` are alike"""
    return re.sub(r"[^0-9a-z]", "", text.lower().removeprefix("dashboard-"))


def matching_dashboard(hass: HomeAssistant, name: str, kind: str | None) -> str | None:
    """The one dashboard named for the appliance, or failing that the one named for its type, such as "Washing
    Machine" for a washer, by its title or its path, and None where there's none or no telling which"""
    found = {path: title for path, title in dashboards(hass).items() if path != DEFAULT_DASHBOARD}
    tiers = [
        [path for path, title in found.items() if _plain(name) in (_plain(title), _plain(path))],
        [
            path
            for path, title in found.items()
            if kind is not None and kind in (name_type(hass, title), name_type(hass, path.replace("-", " ")))
        ],
    ]
    return next((matches[0] for matches in tiers if len(matches) == 1), None)


def appliance_tab(entry_id: str) -> str:
    """The path of an appliance's tab on the appliance dashboard, from its entry, so it stays put when it's renamed"""
    return entry_id.lower()


def appliance_name(entry: ConfigEntry) -> str:
    """The name notifications are sent with, which follows the device rather than the entry's title once it's running"""
    watcher = getattr(entry, "runtime_data", None)
    return str(getattr(watcher, "name", None) or entry_name(entry))


def appliance_entries(hass: HomeAssistant) -> list[ConfigEntry]:
    """The appliances there are, each with a tab on the appliance dashboard, by name"""
    entries = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.data.get(CONF_TYPE) != TYPE_DISCOVERY and entry.disabled_by is None
    ]
    return sorted(entries, key=lambda entry: appliance_name(entry).lower())


def appliance_tabs(hass: HomeAssistant) -> dict[str, str]:
    """The title of each tab of the appliance dashboard, by its path, as the strategy builds them"""
    return {appliance_tab(entry.entry_id): appliance_name(entry) for entry in appliance_entries(hass)}


async def _saved(hass: HomeAssistant, path: str) -> dict[str, Any] | None:
    """What's saved of a dashboard, its views or the strategy that builds them, and None for one Home Assistant makes up
    as it goes, or that can't be read"""
    found = getattr(hass.data.get(LOVELACE_DOMAIN), "dashboards", {})
    # the one Home Assistant starts with is kept without a path until it's been moved to one
    dashboard = found.get(path) or (found.get(None) if path == DEFAULT_DASHBOARD else None)
    load = getattr(dashboard, "async_load", None)
    if load is None:
        return None
    try:
        config = await load(False)
    except HomeAssistantError:
        return None
    return config if isinstance(config, dict) else None


def _is_appliance_dashboard(config: Mapping[str, Any]) -> bool:
    strategy = config.get("strategy")
    return isinstance(strategy, dict) and strategy.get("type") == STRATEGY


def _supernotify_cards_tabs(hass: HomeAssistant, config: Mapping[str, Any]) -> dict[str, str]:
    """The Appliances tab of the Supernotify Cards dashboard, which it shows while there's an appliance, unless it's
    left out by its `hide` or `views` options, its other tabs being for Supernotify, and some only for admins"""
    strategy = config.get("strategy")
    if not isinstance(strategy, dict) or strategy.get("type") != SUPERNOTIFY_CARDS_STRATEGY:
        return {}
    hide, views = strategy.get("hide") or [], strategy.get("views") or []
    if SUPERNOTIFY_CARDS_TAB in hide or (views and SUPERNOTIFY_CARDS_TAB not in views) or not appliance_entries(hass):
        return {}
    return {SUPERNOTIFY_CARDS_TAB: SUPERNOTIFY_CARDS_TAB_TITLE}


async def tabs(hass: HomeAssistant, path: str) -> dict[str, str]:
    """The title of each tab of a dashboard that can be opened by a path of its own, by that path, in the order
    they're shown, and none where they're made up as it opens, but for the appliance dashboard's"""
    config = await _saved(hass, path)
    if config is None:
        return {}
    if _is_appliance_dashboard(config):
        return appliance_tabs(hass)
    if "strategy" in config:
        return _supernotify_cards_tabs(hass, config)
    found: dict[str, str] = {}
    for view in config.get("views") or []:
        # one with no path of its own is opened by its position, which changes as tabs are moved, so isn't offered
        if isinstance(view, dict) and isinstance(tab := view.get("path"), str) and tab and tab not in found:
            found[tab] = str(view.get("title") or tab)
    return found


async def dashboard_choices(hass: HomeAssistant) -> dict[str, str]:
    """Each dashboard, and below it each of its tabs, by what's chosen for it, for the choice of where a tap goes"""
    found: dict[str, str] = {}
    for path, title in dashboards(hass).items():
        found[path] = title
        for tab, tab_title in (await tabs(hass, path)).items():
            found[as_choice(path, tab)] = f"{title} › {tab_title}"
    return found


def as_choice(dashboard: str, tab: str | None) -> str:
    """A dashboard and its tab, as chosen in the settings"""
    return f"{dashboard}{TAB_SEPARATOR}{tab}" if tab else dashboard


def from_choice(value: str) -> Target:
    """The dashboard and its tab, from what's chosen in the settings"""
    dashboard, _, tab = value.partition(TAB_SEPARATOR)
    return dashboard, tab or None


async def _later_match(hass: HomeAssistant, entry: ConfigEntry, name: str) -> Target | None:
    """A dashboard added since the appliance was set up: the one titled with the appliance's name, or failing that,
    its tab on the appliance dashboard, or failing that, the Appliances tab of the Supernotify Cards dashboard, which
    has every appliance on it"""
    named = [path for path, title in _titles(hass).items() if title == name]
    if len(named) == 1:
        return named[0], None
    tab = appliance_tab(entry.entry_id)
    saved = {path: config for path in dashboards(hass) if (config := await _saved(hass, path)) is not None}
    for path, config in saved.items():
        if _is_appliance_dashboard(config):
            return (path, tab) if tab in appliance_tabs(hass) else (path, None)
    for path, config in saved.items():
        if _supernotify_cards_tabs(hass, config):
            return path, SUPERNOTIFY_CARDS_TAB
    return None


async def tap_target(hass: HomeAssistant, entry: ConfigEntry, name: str) -> Target | None:
    """Where a tap on one of the appliance's notifications goes now: the dashboard chosen, or while nothing has been,
    one added since that's for the appliance, and only ever to a dashboard and tab that exist, a tab that's gone
    falling back to its dashboard"""
    options = entry.options
    target: Target | None = None
    if options.get(CONF_DASHBOARD):
        target = options[CONF_DASHBOARD], options.get(CONF_DASHBOARD_TAB)
    elif not options.get(CONF_DASHBOARD_CHOSEN):
        target = await _later_match(hass, entry, name)
    if target is None or target[0] not in dashboards(hass):
        return None
    dashboard, tab = target
    return dashboard, tab if tab and tab in await tabs(hass, dashboard) else None


async def tap_url(hass: HomeAssistant, entry: ConfigEntry, name: str) -> str | None:
    """Where to send a tap, worked out as it's sent, never stored"""
    if (target := await tap_target(hass, entry, name)) is None:
        return None
    return "/" + "/".join(path for path in target if path)
