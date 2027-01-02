---
icon: material/cog-outline
description: How Appliance AutoNotify tracks what appliances are doing and generates appropriate notifications and Live Activities/Updates
---

# How it Works

What goes on behind the notifications, for the curious, and for anyone adding an integration or reporting an issue.

## What Gets Sent

Nothing is polled. Each appliance is followed through the state changes of its own entities, or its power sensor, as Home Assistant reports them, and a notification goes out as soon as one of those says a cycle has started,
moved on or finished.

| When                                   | With Supernotify                                                    | Without             |
| -------------------------------------- | ------------------------------------------------------------------- | ------------------- |
| Cycle starts                           | A Live Activity opened silently on phones. With *Notify start* on, a start notification everywhere, which opens the Live Activity too | Nothing, or with *Notify start* on, a start notification |
| Every 1% of progress, up to 5%, unless the *Live Activity progress steps* are 10% or 20% | Silent update of the Live Activity, on phones only, to show it's under way, a long cycle taking many minutes to get to 5% | Nothing             |
| Every 5% of progress, or the *Live Activity progress steps* chosen | Silent update of the Live Activity, on phones only, with the program under way as its message, such as "Eco 50ºC". With *Notify progress* on, a notification everywhere instead at every 10%, which updates the Live Activity too | Nothing, or with *Notify progress* on, a notification |
| Every 2% of progress from 90%, or by half the steps chosen | Silent update of the Live Activity, on phones only                  | Nothing             |
| Finish time moves by 2 minutes or more, or a twentieth of the time left if more | Silent update of the Live Activity, on phones only, so its timer counts down to the new finish. A move of less than a quarter of the time left, or 15 minutes, waits as long after the last update, so an appliance that keeps changing its estimate is updated at most every 15 minutes, more often near the end | Nothing             |
| Oven warming up                        | Silent update of the Live Activity as the oven warms, see below      | Nothing, or with *Notify progress* on, a notification |
| Oven up to heat                        | "Oven is pre-heated" everywhere, unless *Notify phases* is off       | The same notification, unless *Notify phases* is off |
| Cycle finishes                         | Live Activity closed, then an end notification everywhere, unless *Notify end* is off, with what the cycle came to where the end message asks for it, see [Cycle Totals](#cycle-totals) | End notification, unless *Notify end* is off |
| Robot vacuum or its dock has a fault for 5 minutes, and *Notify faults* is on | Notification of it everywhere, the once, cleared from phones when it's put right | Notification of it, the once |
| Cycle is aborted, or fails             | Live Activity closed, with no end notification                      | Nothing             |

Pausing and resuming an appliance counts as the same cycle. An appliance that is switched off, like an oven,
counts as finished.

With Supernotify v2.22.0 or later, each notification, and each Live Activity as it opens, says where it came from, as
its [source](https://supernotify.rhizomatics.org.uk/latest/usage/notifying/#saying-where-a-notification-came-from): Appliance AutoNotify, the appliance's name, and the entity that says it's running, or for a
power monitored appliance its power sensor. Supernotify keeps it in its archive and shows it in `live_status`, and a
scenario or delivery condition can pick out appliance notifications by it, such as
`{{ notification_source.caller.integration == 'appliance_autonotify' }}`. It's never sent to a phone.

### Replacing the Last Notification

With Supernotify v2.23.0 or later, each notification of a cycle takes the place of the last one where that's possible: on a TV with Herald, in a browser with HTML5, with ntfy, and in Home Assistant's own notifications. So a TV shows one card for the washer, which goes from started to finished, rather than one for each. Being offline, each fault and each maintenance item has a notification of its own, and so does an oven being up to heat.

There's nothing to set up, other than choosing the delivery in the appliance's settings. Phones, speakers and everything else are as before. See [Updating the Last Notification](https://supernotify.rhizomatics.org.uk/latest/usage/notifying/#updating-the-last-notification).

## Support

Each appliance's device has a *Notification support* sensor, under *Diagnostic*, saying how well Appliance AutoNotify supports it:

| Support | What it means |
| --- | --- |
| Supported | Its integration, and its type of appliance through it, have been seen to work with a real one. Power monitored appliances are always supported, going only by their power |
| Known with gaps | Its integration is known here, but its type of appliance hasn't yet been seen to work through it, as support written from the integration's source alone, or, for a robot vacuum, it lacks something its integration's vacuums are expected to have, see [Capabilities and Quirks](capabilities_and_quirks.md) |
| Best effort | Its integration isn't known here, so it's handled as well as can be from what its entities report, as a robot vacuum through an integration other than Ecovacs, Roborock or Roomba+ |

The *Capabilities* section of the appliance's settings says the same, with its make and model and what it goes by, see [Settings](../configuration/settings.md).

For the last two, every change of the entities made use of is kept through the appliance's first 3 cycles, and downloaded with its diagnostics. Once the first is over, a repair asks how it went, with where to say so. That is how support gets right, or gets added.

## Cycle Totals

What a cycle came to, for `{start_time}`, `{duration}`, `{area}`, `{energy}` and `{cost}` in its messages:

- **Start** is when the appliance said it had started, or for a power monitored one, when it first drew power, rather than once it had drawn it for long enough to count as a cycle
- **Duration** is from then until it stopped, not until that was believed: a power monitored appliance's grace period, or a robot vacuum's wait on its dock, isn't counted
- **Energy** is how far the device's energy meter went up over the cycle: the appliance's own, or for a power monitored appliance, its smart plug's. Of the device's energy sensors, one that adds up all it has used, with a state class of `total_increasing`, is taken first, ahead of one of only what was used since the last reading
- **Area** is what a robot vacuum's *Cleaning area* sensor says once it's over, in the unit system of Home Assistant
- **Cost** is that energy at the price of electricity from the grid set on the *Energy* dashboard, either a fixed number or an entity's state, per kWh, or per Wh or MWh where the entity's unit says so

What they're worked out from is kept through a restart of Home Assistant, so a cycle carried on with is still summed up, and the reminders of one already over still say what it came to. Some things can't be known, and are left out of the message:

- All of them, for a cycle already under way when Home Assistant started that hadn't been seen to start, such as when the appliance was first added
- The energy and cost, for a cycle carried on from before an upgrade from a release before 1.1.0, which is timed from when it was said to start, with nothing metered
- The duration, for a power monitored appliance that stopped while Home Assistant was off, there being no knowing when
- The energy and cost, where the meter was reset part way through the cycle, or wasn't known as it started

## Appliances Through Other Integrations

An appliance is found by what its entities do, not by the integration they come from: a sensor of the state of its cycle, whose states include one of a cycle under way, along with whichever of its stage, progress, finish time or time left, and program the integration reports. Integrations that work alike often name these differently, and use different words for the same states, `run` or `active` for a cycle under way and `stop` or `finished` for its end, so those are kept as shared lists of the names and states known, which is all another integration with the same kind of entities needs.

Where an integration goes its own way, it has a profile of its own, used before the shared lists and only for its own entities, so its names can't be mistaken for another integration's. A profile can give:

- Its own names for the entities, as Home Connect Local's `sensor_operation_state`
- Its own states of a cycle, each taken for one of the shared ones, as Miele's `in_use` is `run`
- The cycle state as the stage too, where one state says both, as LG ThinQ's *Rinsing* does
- What else an appliance must have to have a cycle, where every device has the same cycle state, as a Miele fridge has
- How its programs are named, to tell the type of appliance

Progress is worked out from the time, where an appliance reports none: the time the cycle takes, or has taken, against the time it has left. The type of appliance is taken from its programs, or else its entities, then its model, as *Washing machine* or `DEVICE_WASHER`, and failing all of those its name.

A stage that means the cycle is over ends it there, such as a dryer's *Wrinkle prevent*, when it only tumbles its load now and then so it won't crease, though its cycle state stays running for as long as that goes on, and running on from there isn't a new cycle until the cycle state has said it's over.

The same appliance through two integrations, as a Samsung one is through SmartThings and LocalThings, which share its `id`, is set up once, through the integration that reaches it on the local network rather than through the vendor's cloud, or failing that the one that tells more of its cycle. That holds even where support for the local one is in beta and the other's isn't. The other is only listened to while the first can't be
heard from, though an end it told meanwhile still counts once the first goes quiet. An appliance already set up through one isn't offered again when the other is added, and one offered through the cloud is offered through the local network instead once that's found.

## New Integrations

Where an integration names its entities or states its own way, or has more to tell than others, what's different is written down for it, and the rest is taken to work as it does for any other. Support for an integration written from its source, before it has been tried with a real appliance in a home, is in *beta*, for each type of appliance till one of that type has been:

| Integration | Appliances | Issue |
| ----------- | ---------- | ----- |
| [Home Connect Local](https://github.com/chris-mc1/homeconnect_local_hass) | Bosch, Siemens, Neff washers, dryers and others (dishwashers supported) | [#28](https://github.com/rhizomatics/appliance_autonotify/issues/28) |
| [LG ThinQ](https://www.home-assistant.io/integrations/lg_thinq/) | LG dishwashers (washers and dryers supported) | [#27](https://github.com/rhizomatics/appliance_autonotify/issues/27) |
| [Miele](https://www.home-assistant.io/integrations/miele/) | Miele washers, dryers, dishwashers, ovens | [Issues](https://github.com/rhizomatics/appliance_autonotify/issues) |
| [Roomba+](https://github.com/johnnyh1975/ha_roomba_plus) | iRobot Roomba vacuums | [#114](https://github.com/rhizomatics/appliance_autonotify/issues/114) |

LG ThinQ has one state for both whether the appliance is running and what it's doing, such as *Rinsing*, which is shown as its phase, and reports no progress, so it's worked out from the time the cycle takes and the time left, and moved on each minute.

Home Connect Local reports a dishwasher's program phase, such as *Main wash*, which is shown as its phase, where Home Connect reports none.

Miele gives every appliance the same status, a fridge's as much as a washer's, so only one with a program phase too is taken to have a cycle. Its progress is worked out from the time the program has taken and the time it has left.

[PrusaLink](https://www.home-assistant.io/integrations/prusalink/) reports a Prusa 3D printer's print as a cycle, from `printing` to `finished`, with its progress and finish time, and the name of its file as the program. A print that's stopped, or fails, is over with no end notification.

An appliance in beta is set up automatically like any other, and labelled *(beta)* after its integration in its entry's title, as *Washer - Miele (beta)*, until its type has been seen to work. With *Set up appliances automatically* off it's offered as *Discovered* with the same label, saying what that means. Once set up, what it reports through its first three cycles is kept, and once the first has finished a repair asks how it went. Download the diagnostics of the appliance, from its entry under *Appliance AutoNotify* on the *Devices & services* page, and add them to the issue, whether it went well or not, since it takes a cycle on a real appliance to know.

## The Appliance's Device

An appliance watched through its own integration, such as a Home Connect dishwasher or a robot vacuum, has its
Appliance AutoNotify entities on the device it already has, beside the integration's own, as Home Assistant's own
helpers put theirs on the device of what they're made from. Appliances are still found by what their entities do, and
Appliance AutoNotify's own entities are never taken for the appliance's.

With no device of its own listed under it on Appliance AutoNotify's page in Settings, its entry's title says which
integration it's watched through, as *Jill - Roborock*, or *Dishwasher - Home Connect Local*, so it's clear what it is
where there's both Home Connect and Home Connect Local, with *(beta)* after it while support is in beta. The title
keeps up with the appliance's name, unless you rename the entry yourself, which is then kept as you have it.
Notifications still go by the appliance's name alone.

A power monitored appliance gets a device of its own, listed under it on the integration's page, *connected via* the
smart plug, since the plug is other hardware that may later power something else, with no plug to connect through if
its power sensor has none.

!!! note "Upgrading from 1.6"
    Up to 1.6, from Home Assistant 2026.8, an appliance watched through its own integration also had a device of
    Appliance AutoNotify's, linked to the appliance's own. It's removed as the appliance is set up, and its entities
    moved to the appliance's own device, keeping their entity ids.

## Running and To Unload

Each appliance has a *Cycle* binary sensor, and a washer, dryer, washer-dryer or dishwasher, with something to empty,
a *To unload* switch, for dashboard cards and automations. A robot vacuum or an oven has no *To unload*.

| Entity | | On |
| --- | --- | --- |
| *Cycle* | binary sensor, device class *running*, key `running`, shown as *Running* or *Not running* | while a cycle is under way, as Appliance AutoNotify has worked it out, through pauses and the grace period, which may differ from what the appliance's own state says |
| *To unload* | switch, key `to_unload` | from the end of a finished cycle, whether or not its end is notified, until it's seen to |

*To unload* is switched off by *Finished* on a phone, and *Finished* by switching it off, wherever that's done: a tap on
a dashboard card, the switch itself, or an automation. Either way, the end notification is cleared from every phone and
its reminders stop. It's off again once the next cycle starts, and kept through a restart however long it's left.
Switched on by hand, it's only marked to be seen to, with nothing notified.

[Animated Appliance & Energy Cards](https://github.com/skyrotter/ha-appliance-electromenager-cards) find both by their
keys on the device of the power, plug or energy entity a washer, dryer, washer-dryer or dishwasher card is set up with,
so the card animates while it runs and shows a red outline when there's something to unload, with nothing to set up.
The Appliance AutoNotify dashboard gives them to those cards too.
