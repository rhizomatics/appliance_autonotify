---
icon: material/tune-variant
description: The capabilities a robot vacuum can have and the quirks of its integration, how they decide its support level, and how to switch a quirk off.
---

# Capabilities and Quirks

Robot vacuums, even through the same integration, differ in what they report to Home Assistant. A Roborock of most
models says whether it's still cleaning through a recharge, while some others don't. Appliance AutoNotify
goes by what each vacuum has, rather than by a list of models:

- **Capabilities** are what a vacuum can be seen to have from its entities, found for each vacuum as it's set up
- **Quirks** are things its integration does that its entities don't show, each with a workaround here

Both are in the vacuum's diagnostics, under `watcher`, as `capabilities` and `quirks`.

## Capabilities

| Capability | Found from | What it gives | Without it |
| --- | --- | --- | --- |
| `running_sensor` | A *running* binary sensor that comes on as it sets off, as Roborock's *Cleaning* | Back on its dock with it still on is the same cleaning, as when it recharges to carry on. The cleaning is over 30 seconds after it goes off | A recharge part way through can look like the end |
| `partway_status` | A status sensor with states for going back part way through, as Roborock's *Going to wash the mop* or Roomba+'s *Docking mid-mission* | Going back to wash its mop or recharge is the same cleaning, whatever *Goes back part way through* says | Back on its dock straight from cleaning goes by *Goes back part way through* |
| `progress` | Its own progress sensor, as Roborock's *Cleaning progress* or Roomba+'s *Mission – Progress* | The progress bar, and the end 30 seconds after it's back with its progress at 100% | No bar, and the end comes after the *Wait on the dock* |
| `finish_time` | When it will be done, as Roomba+'s *Mission – Estimated end* | A countdown on the Live Activity | No countdown |
| `faults` | Sensors that say what's wrong, as Roborock's *Vacuum error* and *Dock error*, or a *problem* binary sensor whose key says it's an error, as the Narwal's *Error*. Not one for maintenance due, nor of the dock's own state, as Roborock's *Water shortage* | A notification of a fault that lasts 5 minutes, such as "No dustbin", or for a problem sensor, its name, such as "Error" | Only *needs help*, once it has stayed in error |
| `partway_signs` | A dock that's a device of its own, or entities for a mop or water tank | *Goes back part way through* starts on | It starts off |

## Support

The *Support* sensor, see [Support](how_it_works.md#support), is worked out from these, not from a list of models:

| Support | When |
| --- | --- |
| Supported | Its integration has been seen to work, and it has every capability of the vacuums it was seen to work with, and maybe more |
| Known with gaps | Its integration is known here, but either hasn't yet been seen to work with a real vacuum, or the vacuum lacks a capability the vacuums it was seen to work with had |
| Best effort | Its integration isn't known here |

| Integration | Capabilities of the vacuums seen to work | Quirks |
| --- | --- | --- |
| Roborock | `progress` | Progress held at 100 |
| Ecovacs | — | Docked for a moment as it sets off |
| Roomba+ (yet to be seen to work, so *Known with gaps* for now) | `progress`, `finish_time` | Progress held at 100 |
| Any other | — | All of them, to be safe |

So a Roborock with its own *Cleaning progress* is *Supported*, whether or not it has *Cleaning* and sensors of faults
too, while a Roborock Q7, without its own progress, is *Known with gaps*. Its first 3
cycles are kept for its diagnostics, and a repair asks how the first one went.

## Quirks

| Quirk | What its integration does | The workaround | Switched off |
| --- | --- | --- | --- |
| Docked for a moment as it sets off | Reports it docked just after it sets off, and keeps to that while it cleans, as Ecovacs does each time one sets off again after washing its mop | Back within 5 seconds of setting off is only taken as the end after 3 hours with nothing else heard | Back within moments is the end after the *Wait on the dock*, as any other time |
| Progress held at 100 from the cleaning before | Keeps its progress at 100 from the cleaning before until a moment after it sets off, as Roborock and Roomba+ do | No progress is shown, nor taken as the end, until it has dropped below 100 | Its progress is shown from the start |
| Past errors reported again | Reports a past error again for a while after reconnecting to its cloud, while the vacuum carries on, as one real vacuum did for four minutes | It must stay in error for 10 minutes before you're told it needs help | You're told after 30 seconds |

### Switching a Quirk Off

Each quirk is in the collapsed *Quirks* section of the vacuum's settings, on where its integration is known to have it,
or where nothing is known about its integration. Switch one off if your vacuum doesn't do it, to get its end or a
call for help sooner. A quirk left as it was isn't kept as a setting, so it follows whatever is learned about its
integration in later releases.

If you find your integration doesn't have a quirk, or has one not listed here, please
[raise an issue](https://github.com/rhizomatics/appliance_autonotify/issues) with the vacuum's diagnostics, so its
defaults can be put right for everyone.
