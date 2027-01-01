---
icon: material/robot-vacuum
description: Explains how Applianace AutoNotify tracks robot vacuums and generates notifications.
---

# Robot Vacuums

A robot vacuum of any make, through whichever integration Home Assistant has for it, is found and set up like the other appliances.

## Supported Integrations

- **Robot Vacuums**
  - Any using the [Vacuum Integration](https://www.home-assistant.io/integrations/vacuum/), including popular brands like **Ecovacs** and **Roborock**
  - **Ecovacs** and **Roborock** have been seen to work with real vacuums, and are *Supported*. A Roborock without its own *Cleaning progress*, as a Q7, is *Known with gaps*. Roombas through **Roomba+** are in beta, so *Known with gaps* too. A vacuum through any other integration is handled as well as can be from what it reports, as *Best effort*: what it does through its first cycles is kept for its diagnostics, and a repair asks how the first one went, see [Support](how_it_works.md#support)
  - What each vacuum is found to have, and the quirks of its integration allowed for, which can be switched off, are in [Capabilities and Quirks](capabilities_and_quirks.md)

## Cycles and Phases

Cleaning is the cycle: it starts as the vacuum sets off, and ends once it has been back on its dock, or stopped by itself, for 10 minutes after saying it was on its way back.

That wait is *Wait on the dock* in the *End message* settings of the vacuum, to raise for one that goes back part way through
to wash its mop or empty its bin, or lower for one that never does.

A vacuum that goes straight to its dock from cleaning, as one does part way through to wash its mop or fill its tank, is given 30 minutes to set off again
before its cleaning is taken to be over, if it *Goes back part way through*. That setting, in the *End message* settings of the vacuum, is on to begin with for a vacuum that looks as if it might: one with a dock that is a device of its own, as Roborock's is, or with anything its integration names for a mop, water or washing. A dustbin its dock empties doesn't count, since that's done once the cleaning is over. Without any of those it's off, so straight back from cleaning is the end after the *Wait on the dock*, as for a vacuum that says it's on its way back. Turn it on for one that does go back to wash its mop, empty its bin or recharge, or off for one that never does.

Where the vacuum's own status says it's going back to wash its mop, or washing it, as Roborock's *Going to wash the mop* and *Washing the mop* do, or to recharge and carry on, as Roomba+'s *Docking mid-mission* and *Charging mid-mission* do, it's given the 30 minutes too, whatever the setting.

Where the vacuum reports its own progress, as Roborock does, its cleaning is over 30 seconds after it's back on its dock with its progress at 100%, rather than waiting. Where its integration isn't known to have a progress sensor, any percentage of the vacuum's other than its battery that climbs to 100 during a cleaning is taken for its progress, so one that doesn't reach 100, such as a brush's life left, makes no difference. Where it is, only that one counts, so another that reaches 100 while it cleans, such as Roomba+'s *Map learning*, doesn't end it.

Where the vacuum has a sensor of its own for whether it's cleaning, as Roborock's *Cleaning* is, that is followed instead: back on its dock with it still on is the same cleaning, for long continuous cleans, as when it recharges part way through to carry on, and once it goes off the cleaning is over 30 seconds after it's back. Any *running* sensor of the vacuum's that comes on within a minute of it setting off is taken for this, so one that only comes on once it's back, such as its mop drying, makes no difference.

Paused, or on its way back, it's still the same cleaning cycle, and paused once
back on its dock is still the end. A cleaning under way when Home Assistant restarts still has its end told. One that stays in error for 10 minutes while out is told of with a notification of its own, *Bruno needs help*, rather than the end, since some integrations
report a past error again for a while as they reconnect, with the vacuum carrying on.

Where the vacuum's integration reports them, as Roborock's does, its *Cleaning mode* is its program, its *Status*, such as sweeping or relocating, is its status, and its *Cleaning progress* fills the bar of the Live Activity,
once it has dropped from the 100% left by the cleaning before. Most vacuums have no time left to show, so their Live Activity says what they're doing in its message, such as "Vac and mop · Sweeping", and "Returning" on the way back to the dock, whether or not they have a status of their own.

Support for an iRobot Roomba through [Roomba+](https://github.com/johnnyh1975/ha_roomba_plus) is in beta, so it's labelled *(beta)*. A model that maps its rooms has its *Mission – Progress* fill the bar, and its Live Activity count down to its *Mission – Estimated end*, which Roomba+ works out from how long each room has taken before. The *Live Activity timer* can be turned off in its settings to have only the bar. Its *Status* is shown as what it's doing, other than *Running*, which says no more than that it's cleaning. A Roomba without these, such as a 980, has neither the bar nor the countdown.
