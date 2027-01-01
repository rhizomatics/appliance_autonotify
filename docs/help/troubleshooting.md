---
icon: material/wrench-outline
title: Troubleshooting
description: Where to look and what to check when Appliance AutoNotify doesn't notify as expected, and its known limitations
---

# Troubleshooting

## Quirks

Appliances differ a lot in what sensors they offer, what values those sensors offer and other behaviour, even what it appears there's a 'standard' Home Assistant integration for them.

The [Capabilities and Quirks](../usage/capabilities_and_quirks.md) page documents the known ones, and you can switch quirks on or off in the device settings.

![Quirks](../assets/images/quirks.png)

## Repair Issues

Appliance AutoNotify uses the Home Assistant repair system to report configuration problems, in *Settings*, *System*, *Repairs*.

## Logging

Appliance AutoNotify logs a warning, starting `APPLIANCES`, whenever something stops a notification being sent. Look in *Settings*, *System*, *Logs*, and search for `APPLIANCES`.

Enable debug logging for Appliance AutoNotify to see more detailed operation logs:

```yaml
logger:
  logs:
    custom_components.appliance_autonotify: debug
```


## Options

- [AI Agents](./ai_help.md) can give very good help these days, even the free one built into [Google Search](./ai_help.md#google-and-ai-assisted-help).
- [Troubleshooting your configuration](https://www.home-assistant.io/docs/configuration/troubleshooting/) has the generic Home Assistant advice
- Appliance AutoNotify has two kinds of [Diagnostics](https://www.home-assistant.io/integrations/diagnostics/) bundle, each downloaded from ⋮ then *Download diagnostics* beside its entry on the integration's page:
  - an appliance's own, for one that was found but doesn't notify as it should: its settings, entities, and what it reported through its first cycles, with notification targets left out
  - *Automatic discovery*'s, for an appliance that isn't found at all: each device that looks like an appliance but wasn't found to be one, with its make, model and entities' keys, options and states, and no names, areas or entity ids, see [Why is my appliance not found?](faqs.md#why-is-my-appliance-not-found)
- Have a look at the [What's New](../changelog.md), including any breaking changes, and any of the known [Issues](https://github.com/rhizomatics/appliance_autonotify/issues) or [Support Discussions](https://github.com/rhizomatics/appliance_autonotify/discussions).
- Use the [Tools](https://www.home-assistant.io/docs/tools/dev-tools/) to call the action directly, listen to events, or view states
  - At present actions are limited to snoozing or resetting the maintenance schedule for an appliance


## Advanced Agent Usage
- If you have a desktop or coding agent, then giving it access to Home Assistant config makes it much easier to resolve issues and correct config.
  - Easiest way of doing that is with the [Samba Share](https://github.com/home-assistant/addons/tree/master/samba) app for Home Assistant.
  - For example, on a Mac you can have the local `/Volumes/config` reading the main `\config` directory of Home Assistant.
  - Caution is due where passwords and other secrets inside the Home Assistant directory could be exposed.
- The *Assist* integration also supports [MCP](https://www.home-assistant.io/integrations/mcp/) for queries
- For more advanced usage, the [Home Assistant REPL](../developer/ha_repl.md) developer shell can give easy agent access to the APIs, or deep access direct into the live internals and database with `live` mode. The latter is the sharpest tool available for agents.

See also the [FAQs](./faqs.md).

## Known Limitations

- Supernotify `v2.14.0` recommended as minimum, though most features will work with earlier releases
- On a Samsung phone, the status bar chip, the Now Bar and the appliance's colour only show with the developer option
  *Live notifications for all apps* turned on. See [Android and iOS](../usage/mobile_platforms.md) for everything each platform shows
- On Android the notifications go in their own *Appliances* channel, made with sound the first time, since a Live Update in the app's usual channel is silent. Its sound can be changed in the phone's settings for the Home Assistant app, and is kept from then on

- Pre-heating is the only phase of a Home Connect appliance's cycle there is to tell of, since Home Connect reports none for a dishwasher or washer, such as pre-wash or rinse
- An appliance with a stage but no progress, such as a Samsung one through SmartThings, has its Live Activity brought up to date only as its stage changes, so its time remaining may lag a change of its finish time until then

- If the appliance never reports the end of its cycle, the Live Activity stays on the phone until dismissed
- A cycle under way survives a Home Assistant restart: it isn't told of as started again, and the wait to see that it's over, or for a reminder, carries on from where it was, unless Home Assistant has been off for more than a day. One older than that isn't carried on with, but its Live Activity is closed once Home Assistant has started, without an end notification. A power monitored appliance that stopped while Home Assistant was off has its end told without `{duration}`, there being no knowing when it stopped, though the energy it used and its cost are still told
- An appliance that stops without saying it has finished or been switched off is taken to be finished 10 seconds later, in case it carries on, as an oven does when its settings are changed
- An oven has no pre-heating bar until Home Connect first reports its temperature, which isn't known after a restart of Home Assistant until the oven is next heating
- An oven started from its own controls often has no pre-heating bar or pre-heated notification at all, since Home Connect may then never give Home Assistant the temperature it's set to, see [Oven Pre-heating](../usage/kitchen_appliances.md#pre-heating)
- Progress, time remaining and the program are only shown where the appliance reports them, so never for a power monitored appliance
- A robot vacuum that goes back to its dock to recharge part way through, saying it's on its way back as it does at the end, has two cleanings told if it charges for longer than its *Wait on the dock*, unless it has a sensor for whether it's cleaning, since otherwise there's no telling that dock from the last
- A robot vacuum whose integration never says it's on its way back is told to be finished 30 minutes after it's back on its dock
- Some integrations, such as Ecovacs, report a robot vacuum docked within a second of setting off and keep to that while it cleans, so being docked that soon is only believed after 3 hours with nothing else heard, which is when one stopped just as it set off is told to be finished
- An oven still warming up when Home Assistant restarts is still shown as pre-heating, and told of once up to heat, unless it got there while Home Assistant was off. One switched on while Home Assistant was off isn't shown as pre-heating, since there's no knowing whether it has been up to heat, only with its program and temperature
- An oven with no timer set reports its progress as 100%, so that is what the bar shows once it's up to heat

### Python and Home Assistant Compatibility

The component automatically runs the entire test suite against the latest Home Assistant, and the version from 6 months before, so that broad range of compatibility is maintained for the majority of Home Assistant users.

2026.2 was the last Home Assistant release to support Python 3.13, which pre-dates the first release of Appliance Autonotify, so it has never supported anything less than Python 3.14.
