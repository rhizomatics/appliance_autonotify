"""Schema validation library, for the range of Home Assistant versions supported

Home Assistant 2026.10 replaced voluptuous with probatio, aliasing `voluptuous` to it at runtime
so that `import voluptuous` carries on working. Earlier versions, supported here until they are
more than 6 months old, only have voluptuous.

Home Assistant 2026.8 also gave each device a single config entry, with devices of different entries linked by the
identifiers and connections they share. Before that, the same identifiers would add the entry to the appliance's own
device, so an appliance's device is only made where devices are linked, and earlier versions go without it.

So voluptuous is still what is imported at runtime, whichever library that turns out to be, while
type checking is against probatio, since that is what the current Home Assistant type hints expect.

Home Assistant 2026.12 fills in the title and icon of a dashboard picked from Community dashboards, so the appliance
dashboard is only offered from then on.
"""

from typing import TYPE_CHECKING

from homeassistant.const import MAJOR_VERSION, MINOR_VERSION
from homeassistant.helpers import device_registry as dr

if TYPE_CHECKING:
    import probatio as vol
else:
    import voluptuous as vol

# only there once a device belongs to a single config entry
LINKED_DEVICES: bool = hasattr(dr.DeviceRegistry, "async_get_device_by_identifier")
# a dashboard strategy's own title and icon, as it's added from Community dashboards
DASHBOARD_STRATEGIES: bool = (MAJOR_VERSION, MINOR_VERSION) >= (2026, 12)


def all_devices(registry: dr.DeviceRegistry) -> list[dr.DeviceEntry]:
    """Every device, which iterating the registry's devices gives in later releases, where before it gave their ids, the
    mapping now deprecated"""
    return [
        device if isinstance(device, dr.DeviceEntry) else registry.devices[device]  # type: ignore[index,unused-ignore]
        for device in registry.devices
    ]


def device_by_identifier(
    registry: dr.DeviceRegistry, identifier: tuple[str, str], config_entry_id: str
) -> dr.DeviceEntry | None:
    """The device a config entry has by an identifier, which before a device belonged to a single config entry was
    unique across them"""
    if LINKED_DEVICES:
        return registry.async_get_device_by_identifier(identifier, config_entry_id)
    return registry.async_get_device(identifiers={identifier})


def device_entries(device: dr.DeviceEntry) -> set[str]:
    """The config entries a device belongs to: from Home Assistant 2026.8 its single one, as `config_entries` is
    deprecated from 2026.12"""
    if LINKED_DEVICES:
        return {device.config_entry_id}
    return set(device.config_entries)


__all__ = ["DASHBOARD_STRATEGIES", "LINKED_DEVICES", "all_devices", "device_by_identifier", "device_entries", "vol"]
