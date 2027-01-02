---
icon: material/road-variant
description: Future plans and ideas for Appliance AutoNotify
---

# Roadmap

## Key References

This plugin is a result of [Supernotify](https://supernotify.rhizomatics.org.uk) proposals [RFC-0004](https://supernotify.rhizomatics.org.uk/latest/developer/rfcs/0004-household_appliances_auto_notifier) and the more general [RFC-0003](https://supernotify.rhizomatics.org.uk/latest/developer/rfcs/0003-auto_notifier/).

The feedback from this first auto notify implementation is intended to be applied back to Supernotify itself, the proposal in [RFC-0005](https://supernotify.rhizomatics.org.uk/latest/developer/rfcs/0005-supernotify-tracked-notifications/)

## Enhancements

- ETA in the start message (`{start_time}`, `{duration}`, `{energy}` and `{cost}` are done)
- Bambu Lab 3D printers, through ha-bambulab, see [#22](https://github.com/rhizomatics/appliance_autonotify/issues/22). Prusa printers, through PrusaLink, are done
- Add spoken message support to advanced, for Supernotify only
- Rotated messages to alleviate the tedium
- From 2027-01-14: remove the *Advanced* `live_actions` switch, `CONF_LIVE_ACTIONS` and the Live Activity sent with
  the notifications in `watcher.py`. Live actions through Supernotify have been the default since 2026-12-14, and the
  switch is only a fallback while that beds in. Keep the old path only where Supernotify lacks live actions, if it's
  still wanted
- A redesign of the dashboard tabs, closer to the device page, after 1.6.0. Two known problems to start from:
  *Activity* was meant to sit top right beside the main card, as on the device page, but lands bottom left on a real
  dashboard (the #135 layout was only generated in Node, so check a real sections view in a browser); and the many
  entity tiles in *Controls* and the other sections look untidy
- Learn from the électroménager cards' own appliance logic, which is generic rather than per model: a 20-minute
  low-power drying window for dishwashers, power thresholds (heat 1000 W, spin 200 W, run 10 W), state words in
  several languages, SmartThings' `none` as idle. Their phase thresholds (skyrotter's #51) can be used, with credit,
  and their issues are a source of real models' quirks
