---
icon: material/robot-vacuum
description: Explains how Applianace AutoNotify tracks robot vacuums and generates notifications.
---

# Robot Vacuums

A robot vacuum of any make, through whichever integration Home Assistant has for it, is found and set up like the other appliances.

## Supported Integrations

- **Robot Vacuums**
  - Any using the [Vacuum Integration](https://www.home-assistant.io/integrations/vacuum/), including popular brands like **Ecovacs** and **Roborock**

## Cycles and Phases

Cleaning is the cycle: it starts as the vacuum sets off, and ends once it has been back on its dock, or stopped by itself, for 10 minutes after saying it was on its way back.

That wait is *Wait on the dock* in the *End message* settings of the vacuum, to raise for one that goes back part way through
to wash its mop or empty its bin, or lower for one that never does.

A vacuum that goes straight to its dock from cleaning, as one does part way through to wash its mop or fill its tank, is given 30 minutes to set off again
before its cleaning is taken to be over.

Where the vacuum reports its own progress, as Roborock does, its cleaning is over 30 seconds after it's back on its dock with its progress at 100%, rather than waiting. Any percentage of the vacuum's other than its battery that climbs to 100 during a cleaning is taken for its progress, so one that doesn't reach 100, such as a brush's life left, makes no difference.

Where the vacuum has a sensor of its own for whether it's cleaning, as Roborock's *Cleaning* is, that is followed instead: back on its dock with it still on is the same cleaning, for as long as 6 hours, as when it
recharges part way through to carry on, and once it goes off the cleaning is over 30 seconds after it's back. Any *running* sensor of the vacuum's that comes on within a minute of it setting off is taken for this, so
one that only comes on once it's back, such as its mop drying, makes no difference.

Paused, or on its way back, it's still the same cleaning cycle, and paused once
back on its dock is still the end. A cleaning under way when Home Assistant restarts still has its end told. One that stays in error for 10 minutes while out is told of with a notification of its own, *Bruno needs help*, rather than the end, since some integrations
report a past error again for a while as they reconnect, with the vacuum carrying on.

Where the vacuum's integration reports them, as Roborock's does, its *Cleaning mode* is its program, its *Status*, such as sweeping or relocating, is its status, and its *Cleaning progress* fills the bar of the Live Activity,
once it has dropped from the 100% left by the cleaning before. A vacuum has no time left to show, so its Live Activity says what it's doing in its message, such as "Vac and mop · Sweeping", and "Returning" on its way back to its dock, whether or not it has a status of its own.
