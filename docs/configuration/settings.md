---
icon: material/application-settings
description: All of the ways to tune AutoNotify if the automatic settings don't quite suit your needs
---
# Settings

Nothing needs changing for notifications to work. Each appliance on the integration's page has settings:

- *Notify Start* and *Notify End* switches
 - the start off and the end on by default
- *Notify phases* switch
  -  on by default for ovens
- *Notify progress* switch
  - off by default, switch on to get the percentage or ETA regularly notified
- *Notify faults* switch
  - only for a robot vacuum with a sensor of what's wrong with it or its dock, as Roborock's *Vacuum error* and *Dock error*. On by default, to be told of a fault that has lasted 5 minutes, such as "Jill: No dustbin", on its dock or off it, cleared once it's put right
  - not for a low battery, which the vacuum sees to itself. Home Assistant has no such sensor yet for some models, such as the Roborock Q10
- *Notify offline after*
  - minutes the appliance must be unavailable, as when it has dropped off Wi-Fi and its integration can't reach it, before you're told it's offline, such as "Dishwasher is offline since 23:10", and then told when it's back, such as "Dishwasher is back online after 9 h 20 min", in place of the first
  - 0 by default, for none, since an appliance switched off at the wall is offline too. Choose it for one that's always left on, so it can't go quiet without a word
  - a power monitored appliance is offline when its smart plug's power sensor is unavailable
- *Live Activity timer*, and what the *Live Activity shows*
  - The timer counts down the time left, where the appliance reports when it will finish, on by default
  - Tick any of the *Program*, such as "Intensive 70ºC", the *Phase*, such as "Drying" or "Relocating", and the *State*, such as "Paused" or "Returning", all ticked by default
  - Supernotify required for these options
- *Dashboard to open*
  - when a notification or the Live Activity is tapped.
  - Can be any Home Assistant dashboard, use one for all appliances, or create a dashboard just for that appliance and hide it from the app side panel so it doesn't clutter up the ap
  - Set when the appliance is added to a dashboard named for it, such as "Dishwasher", or for its type, such as "Washing Machine" for a washer, by its title or its path, so long as there's only one that matches. Change it or clear it like any other setting, it isn't set again

## Notification Options

With *Notify start* or *Notify end* off, that notification isn't sent, but the Live Activity is still opened and closed, silently and on phones only. The dashboard is a choice of those in Home Assistant, never a URL to type in, so a notification can't be made to open anything else.

| Section              | What it does                                                                                 |
| -------------------- | -------------------------------------------------------------------------------------------- |
| Start message        | The title and message sent when the appliance starts, shown as they'll be sent, such as "Dishwasher started". Clear a box to go back to the usual wording. `{program}` is replaced by the program under way, as Home Assistant shows it, such as "Eco 50ºC", and by nothing for an appliance that reports none. `{start_time}` is replaced by the time it started, such as 11:29, here and in the end message, see [What a Cycle Came To](../usage/notifications.md#what-a-cycle-came-to) |
| End message          | The same for when it finishes, such as "Dishwasher is finished". `{duration}`, `{energy}` and `{cost}` are replaced by how long it ran, the energy it used and what that cost, see [What a Cycle Came To](../usage/notifications.md#what-a-cycle-came-to). With Supernotify, also a *Reminder*, see below |
| Notification targets | With Supernotify, *Targets* is the same choice of entities, devices, areas, floors and labels as any Supernotify notification, *Custom targets* is for those outside Home Assistant, such as e-mail addresses or phone numbers, and *Deliveries* limits notifications to those chosen. Leave them empty for Supernotify to choose. Without Supernotify, *Targets* is a choice of notify entities, and left empty means every phone with the Home Assistant app |

## Live Activity Options

What the *Live Activity shows* is whichever of the program, the phase and the state are ticked, each only where the appliance reports it and has something to say:

- **Program**, such as "Eco 50ºC", worth unticking for an appliance that's always on the same one, a dishwasher, say, and worth keeping for one that isn't, such as an oven
- **Phase**, the part of the cycle it's in, such as a pre-rinse, a dryer drying then cooling, an oven pre-heating, or a robot vacuum relocating
- **State**, only when it's more than running, such as paused, waiting for something to be done, or a robot vacuum returning to its dock

Any that says no more than another is left out, such as a vacuum's status of "Returning home" beside its "Returning".

With the timer, the time left counts down on the Lock Screen of an iPhone in place of the message, so what's shown goes in the title beside the name, such as "Dishwasher · Eco 50ºC · Main wash", as much as fits: the program is left out first, then the phase, while the state, there least often and most worth knowing when it is, stays. The message has the progress, such as "40% complete". Turn the timer off to have the name alone as the title, and what's shown in the message, where there's room for all of it.

## Advanced

*Live Activity through Supernotify's live actions* is on by default, and offered with Supernotify v2.21.0 or later.
The Live Activity is started, updated and ended with Supernotify's `live_start`, `live_update` and `live_end` actions,
rather than as part of the notifications, and Supernotify takes care of opening and closing it, see
[Live Activities](https://supernotify.rhizomatics.org.uk/latest/usage/live_activities/).

It's there as a fallback: should there be new problems with the Live Activity, switch it off to go back to the Live
Activity sent with the notifications, as before Supernotify v2.21.0, and please
[raise an issue](https://github.com/rhizomatics/appliance_autonotify/issues).

- The Live Activity is always quiet. *Notify start* and *Notify end* send their notifications beside it, so a phone
  shows the notification and the Live Activity as two items
- At the end, the Live Activity is closed straight away when *Notify end* sends its notification, which is what's
  seen and kept. Otherwise it shows the end message for 30 seconds before it's closed. A cycle abandoned closes it
  straight away
- Each update sends Supernotify only what has changed, such as the progress or the phase. The message says what the
  appliance is doing, or where it doesn't say, keeps the start message, the bar already showing how far along it is
- It goes to the people or phones in *Targets*, where chosen, and otherwise to every phone that can show one.
  *Deliveries* and *Custom targets* don't apply to it
- Progress updates leave nothing in Supernotify's archive
