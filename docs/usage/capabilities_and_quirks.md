---
icon: material/tune-variant
description: What each integration really reports for robot vacuums and kitchen appliances, its quirks, and how Appliance AutoNotify allows for them. Useful for your own automations and dashboard cards too.
---

# Capabilities and Quirks

Appliances differ in what they report to Home Assistant, even through the same integration. A Roborock of most
models says whether it's still cleaning through a recharge, while some others don't. This page records what's been
learned about each integration, from real appliances and from the integrations' source:

- **Capabilities** are what an appliance can be seen to have from its entities
- **Quirks** are things its integration does that its entities don't show

[By integration](#by-integration) is written in plain Home Assistant terms, for anyone building their own
notifications, automations or dashboard cards, such as
[Animated Appliance & Energy Cards](https://github.com/skyrotter/ha-appliance-electromenager-cards). The rest of the page
is how Appliance AutoNotify uses it for robot vacuums, which it goes by what each vacuum has, rather than by a list of
models. A vacuum's capabilities and quirks are in its diagnostics, under `watcher`, as `capabilities` and `quirks`.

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

The *Notification support* sensor, see [Support](how_it_works.md#support), is worked out from these, not from a list of models:

| Support | When |
| --- | --- |
| Supported | Its integration has been seen to work, and it has every capability of the vacuums it was seen to work with, and maybe more |
| Known with gaps | Its integration is known here, but either hasn't yet been seen to work with a real vacuum, or the vacuum lacks a capability the vacuums it was seen to work with had |
| Best effort | Its integration isn't known here |

| Integration | Capabilities of the vacuums seen to work | Quirks |
| --- | --- | --- |
| Roborock | `progress` | Progress held at 100 |
| Ecovacs | — | Docked for a moment as it sets off |
| Roomba+ (in beta, so *Known with gaps* for now) | `progress`, `finish_time` | Progress held at 100 |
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

## By integration

What each integration has been found to report, and how it's known: **seen** on a real appliance, or **source**, read
from the integration's code without one to try. The issues linked have the details. Entity names are as Home Assistant
shows them in English, with their translation keys, which stay the same in every language, in brackets.

### Robot vacuums

#### Roborock

Seen on a `roborock.vacuum.ss07`, which has *Status* and *Cleaning progress* but neither *Cleaning* nor the error
sensors; the statuses were checked in Home Assistant's own Roborock source, as of 2026.12
([#108](https://github.com/rhizomatics/appliance_autonotify/issues/108)).

| What | How it behaves | Known |
| --- | --- | --- |
| *Status* (`status`) | Most models. Tells a trip back to wash the mop (`going_to_wash_the_mop`, then `washing_the_mop` on the dock) from going home (`returning_home`, `docking`). Going home doesn't say whether the cleaning is over or it's going to recharge and carry on. `emptying_the_bin` usually comes after a run | Source, and seen |
| Q7 and Q10 status | A Q7 has its own `q7_status`, with only `docking` for any return, then `mop_cleaning` and `mop_airdrying`. A Q10 has `status` with fewer values: `returning_home`, `emptying_the_bin`, `charging`, and none for washing a mop. Neither can say why it went back | Source |
| *Cleaning* (`in_cleaning`) | A running binary sensor that comes on as it sets off, stays on through a recharge part way through, and goes off only once the cleaning is over: the best end signal there is. Not every model has it: the `ss07`, Q7 and Q10 don't | Source |
| *Cleaning progress* (`clean_percent`) | Stays at 100 from the cleaning before until a moment after it sets off, so 100 at the start isn't the end | Seen |
| *Vacuum error* (`vacuum_error`), *Dock error* (`dock_error`) | Say what's wrong, such as "No dustbin". Only on some models | Source |
| Dock problems | `problem` binary sensors of the dock's own state, such as *Water shortage* (`water_shortage`), `dirty_box_full` and `clean_fluid_empty`, on models that also have *Dock error* ([#123](https://github.com/rhizomatics/appliance_autonotify/issues/123)) | Source |
| *Dust collection*, *Empty dustbin* | The dock emptying the bin, once the cleaning is over, not a trip back part way through | Seen |
| Dock, water boxes | The dock is a device of its own; clean and dirty water boxes are signs of a mop, so of trips back to wash it | Source |
| *Cleaning time* (`cleaning_time`), *Cleaning area* (`cleaning_area`), *Current room* (`current_room`), *Cleaning mode* (`cleaning_mode`), map (`map`) | What the cleaning has done and how. The map is an image, not a camera | Seen |

#### Ecovacs

| What | How it behaves | Known |
| --- | --- | --- |
| Docked as it leaves | Reported `docked` within a second of most times it sets off, as each time it sets off again after washing its mop, and stays `docked` while it cleans, until it's back to wash its mop | Seen |
| Paused once back | Reported `paused` a minute or two after it's back on its dock, which isn't setting off again | Seen |
| Lifespans and their reset buttons | A sensor of how much life each part has left, with a button to reset it, its key the part's with `reset_` before it | Seen |

#### Roomba+

From its source ([#114](https://github.com/rhizomatics/appliance_autonotify/issues/114)), not yet tried on a Roomba with both entities. A Roomba 980 has neither *Mission – Progress* nor *Mission – Estimated end*.

| What | How it behaves | Known |
| --- | --- | --- |
| *Mission – Progress* | Held at 100 from the mission before until it has set off | Source |
| *Mission – Estimated end* | When it will be done, for a countdown | Source |
| *Status* | `docking_mid_mission` and `charging_mid_mission` are a recharge part way through. `running` says no more than that it's cleaning | Source |
| *Map learning* | Can reach 100% part way through a cleaning, so isn't a sign of the end | Source |

#### Narwal

Seen on a Freo 20 with `narwal` 1.0.12 ([#107](https://github.com/rhizomatics/appliance_autonotify/issues/107)).

| What | How it behaves | Known |
| --- | --- | --- |
| Trips back part way through | Don't show at all. Through a vacuum-and-mop run that went back to wash its mop, the vacuum stays `cleaning`, apart from pauses of a few seconds, *Docked* stays off and charging stays `not_charging`. A run looks like one unbroken cleaning, which is what's wanted for its end | Seen |
| *Error* (`error`) | A problem binary sensor, on while there's an error, that can't say what. Errors of a few seconds are common, as when it catches on the edge of a mat and pauses | Seen |
| Stuck and given up | Paused, then after an hour `idle`, away from its dock | Seen |
| *Last clean result* (`last_clean_result`) | No use as an end signal: it stayed `normal_end` through a run it gave up on, and a run that ends as the one before shows no change in Home Assistant | Seen |
| *Remaining time* (`remaining_time`) | `unknown` while cleaning, `unavailable` docked: no countdown | Seen |
| *Mop strength*, *Mopping humidity* (`water`) | Signs of a mop | Seen |
| *Maintenance required*, *Replacement required* | Maintenance due, not a fault of the cleaning | Seen |

### Home appliances and 3D printers

See [How it works](how_it_works.md) for the integrations and how an appliance is found.

| Integration | How it behaves | Known |
| --- | --- | --- |
| Home Connect | An oven started with its own knobs or buttons often leaves *Setpoint temperature* unavailable for the whole cycle, and many ovens send *Pre-heat finished* only now and then, or never ([Kitchen appliances](kitchen_appliances.md)). A dishwasher reports no program phase. Programs are keys such as `dishcare_dishwasher_program_eco_50`, which Home Assistant translates when it shows them | Seen |
| Home Connect Local | Reports a dishwasher's program phase, such as *Main wash*, under its own entity names, such as `sensor_operation_state` | Seen |
| LG ThinQ | One state says both that it's running and what it's doing, such as *Rinsing*. No progress: it has to be worked out from the time the cycle takes and the time left | Source |
| Miele | Every appliance has the same status, a fridge's as much as a washer's, so only one with a program phase has a cycle. `in_use` is running. No progress: worked out from the time taken and the time left | Source |
| PrusaLink | *Printer state* (`printer_state`) is the cycle state: `printing` runs, `paused` pauses and `finished` ends it normally. `stopped` and `error` abandon the cycle without an end notification; `attention` keeps it active. `busy` is not a print cycle and should remain idle. *Progress* (`progress`) is percentage complete, *Print finish* (`print_finish`) is the finish timestamp and *Filename* (`filename`) is the active print. Progress stays at 0% while the printer warms up, and a print can run past its finish time ([#22](https://github.com/rhizomatics/appliance_autonotify/issues/22)) | Seen, on one completed print on a Prusa Core One. `stopped`, `attention` and `error` from Source |
| SmartThings and LocalThings | The same Samsung appliance through both shares its `id`, one through the cloud and the other on the local network | Seen |

Found something about your integration that isn't here, or is wrong? Please
[raise an issue](https://github.com/rhizomatics/appliance_autonotify/issues), with the appliance's diagnostics if you
use Appliance AutoNotify, or what you saw in its history if not.
