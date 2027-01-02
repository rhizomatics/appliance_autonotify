---
icon: material/power-plug
description: Explains how Appliance AutoNotify is able to integrate with non-smart appliances using power monitors
---

# Power Monitored Appliances

An appliance with no supported integration can be added if a sensor measures the power it draws.

1. On Appliance AutoNotify's page, in *Settings*, *Devices & services*, choose *Add appliance*
2. Choose *Power monitored appliance*
3. Give the appliance a name, and choose its power sensor

A power monitor named for a washing machine, dryer, dishwasher, oven or 3D printer, in English or in the language of Home Assistant, such as a smart plug called *Washing machine*, *Waschmaschine* or *Lavatrice*, is found by itself and offered as *Discovered*, with its sensor and plug already filled in. It's never set up without asking, even with *Set up appliances automatically* on, since a name is only a guess, and the threshold is worth checking first. Estimated or derived power sensors, such as Powercalc's, are left out.

| Setting         | Default    | What it does                                                                              |
| --------------- | ---------- | ----------------------------------------------------------------------------------------- |
| Power threshold | 1 W        | The appliance is running while it draws more than this                                    |
| Grace period    | 60 seconds | How long power must stay at or below the threshold before the cycle is over, so short drop outs are ignored |
| Minimum running time | 0 seconds | How long power must have been above the threshold before it counts as a cycle, so a door opened or a button pressed is ignored |
| Smart plug      | None       | The switch the appliance is plugged into, offered as a button on the end notification to switch it off |
| Switch Off button | On       | Whether the end notification has the *Switch Off* button, with a *Smart plug* chosen. Turn it off for a plug better left on |

Raise the grace period for appliances that pause mid-cycle, such as a washing machine soaking. Set a minimum running time, 60 seconds or so, for appliances that draw a little power when their door is opened or a button pressed, such as a
dishwasher whose light comes on, so that isn't notified as a cycle. Time above the threshold adds up across drop outs shorter than the grace period, so a cycle that pauses as it starts still counts.

## Icons

The icon of a notification follows the type of appliance: dishwasher, washer, dryer, washer dryer, oven, hob, hood, coffee maker, cleaning robot, air conditioner or 3D printer. A power monitored appliance has none to go by, so its name is used instead, as in "Washer" or "Kettle".
