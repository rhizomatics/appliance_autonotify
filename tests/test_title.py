"""The title of an appliance's entry, which says which integration it's watched through"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import patch

from homeassistant.const import CONF_DEVICE_ID
from homeassistant.helpers import device_registry as dr

from custom_components.appliance_autonotify.const import DOMAIN
from custom_components.appliance_autonotify.title import entry_name
from tests.ha_testing import MockConfigEntry

from .conftest import add_appliance, setup_watcher
from .test_strategy import add_plug, setup_power

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


async def test_integration_appliance_title_names_its_integration(hass: HomeAssistant) -> None:
    """Listed in Settings with no device of its own beneath, so the title tells, say, Home Connect from Home Connect
    Local, while notifications still go by the appliance's own name"""
    appliance = add_appliance(hass)
    with patch("custom_components.appliance_autonotify.title.integration_name", return_value="Home Connect Local"):
        entry = await setup_watcher(hass, appliance)

    assert entry.title == "Dishwasher - Home Connect Local"
    assert entry.runtime_data.name == "Dishwasher"
    assert entry_name(entry) == "Dishwasher"

    # and once set up again, it isn't added twice
    with patch("custom_components.appliance_autonotify.title.integration_name", return_value="Home Connect Local"):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.title == "Dishwasher - Home Connect Local"
    assert entry.runtime_data.name == "Dishwasher"


async def test_title_follows_the_appliance_name(hass: HomeAssistant) -> None:
    appliance = add_appliance(hass)
    entry = await setup_watcher(hass, appliance)
    assert entry.title == "Dishwasher - home_connect"

    dr.async_get(hass).async_update_device(appliance.device_id, name_by_user="Big Dishwasher")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.title == "Big Dishwasher - home_connect"
    assert entry.runtime_data.name == "Big Dishwasher"


async def test_title_given_by_the_user_is_kept(hass: HomeAssistant) -> None:
    appliance = add_appliance(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Kitchen dishwasher",
        unique_id=appliance.device_id,
        data={CONF_DEVICE_ID: appliance.device_id},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.title == "Kitchen dishwasher"
    assert entry_name(entry) == "Kitchen dishwasher"
    # notifications going by the appliance's name, as they always have
    assert entry.runtime_data.name == "Dishwasher"


async def test_power_monitored_appliance_title_is_its_name(hass: HomeAssistant) -> None:
    """Its device is listed beneath its entry, and its title is the name its notifications go by"""
    power, _, switch = add_plug(hass)
    entry = await setup_power(hass, "Tumble Dryer", power_entity=power, switch_entity=switch)

    assert entry.title == "Tumble Dryer"
    assert entry.runtime_data.name == "Tumble Dryer"
