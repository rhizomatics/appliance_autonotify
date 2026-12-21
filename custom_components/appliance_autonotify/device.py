"""The device of each appliance's entry, linked to the device Home Assistant already has for it"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.const import CONF_DEVICE_ID, CONF_TYPE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .compat import LINKED_DEVICES, device_by_identifier
from .const import CONF_POWER_ENTITY, DOMAIN, TYPE_POWER

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry


def appliance_entities(
    registry: er.EntityRegistry, device_id: str, include_disabled_entities: bool = False
) -> list[er.RegistryEntry]:
    """The entities of a device that say what the appliance does, not Appliance AutoNotify's own, which are on the
    appliance's device too, and would otherwise be taken for its own, as Running for a vacuum's Cleaning"""
    return [
        entity
        for entity in er.async_entries_for_device(registry, device_id, include_disabled_entities)
        if entity.platform != DOMAIN
    ]


def source_device(hass: HomeAssistant, entry: ConfigEntry) -> dr.DeviceEntry | None:
    """The device the appliance is watched through: its own, or for one known by its power, the plug's"""
    if entry.data.get(CONF_TYPE) == TYPE_POWER:
        power = er.async_get(hass).async_get(entry.options.get(CONF_POWER_ENTITY, ""))
        device_id = power.device_id if power is not None else None
    else:
        device_id = entry.data.get(CONF_DEVICE_ID)
    device = dr.async_get(hass).async_get(device_id) if device_id else None
    # not a child device of another, such as a part of a bigger appliance, which shares no hardware of its own to link to
    return device if isinstance(device, dr.DeviceEntry) else None


@callback
def async_register_device(hass: HomeAssistant, entry: ConfigEntry, name: str) -> dr.DeviceEntry | None:
    """A device for an appliance known by its power, so the appliance has a device of its own, other than the plug it's
    watched through, which is other hardware and may later power something else: listed under the entry on the
    integration's page, and connected via the plug, by an identifier of its own, so never merged with another's.

    An appliance watched through its own integration has none, its entities being on the device it already has, as
    Home Assistant's own helpers put theirs, so cards and automations find them with the appliance's own. One kept from
    an earlier version is removed, its entities moved first, so they keep their entity ids"""
    source = source_device(hass, entry)
    if entry.data.get(CONF_TYPE) != TYPE_POWER and source is not None:
        # only where devices are linked, as before that a device of the entry's could be the appliance's own, shared
        if LINKED_DEVICES:
            _async_remove_own_devices(hass, entry, source)
        return None
    area = ar.async_get(hass).async_get_area(source.area_id) if source is not None and source.area_id else None
    via: dict[str, Any] = {}
    # a power sensor of no device has nothing to connect through
    if source is not None and LINKED_DEVICES:
        via = {"via_device_id": source.id}
    elif source is not None and source.identifiers:
        # by one of its identifiers, before a device could be given by its id
        via = {"via_device": next(iter(sorted(source.identifiers)))}
    return dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(entry.domain, entry.entry_id)},
        name=name,
        suggested_area=area.name if area is not None else None,
        **via,
    )


@callback
def _async_remove_own_devices(hass: HomeAssistant, entry: ConfigEntry, source: dr.DeviceEntry) -> None:
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        for entity in er.async_entries_for_device(entities, device.id, include_disabled_entities=True):
            if entity.config_entry_id == entry.entry_id:
                entities.async_update_entity(entity.entity_id, device_id=source.id)
        devices.async_remove_device(device.id)


@callback
def entity_device(hass: HomeAssistant, entry: ConfigEntry) -> dr.DeviceEntry | None:
    """The device an appliance's entities are on: the entry's own, as one known by its power has, linked via the plug,
    or else the device the appliance is watched through, its own device in its integration"""
    own = device_by_identifier(dr.async_get(hass), (DOMAIN, entry.entry_id), entry.entry_id)
    return own or source_device(hass, entry)
