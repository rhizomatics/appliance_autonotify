---
icon: material/application-settings
description: All of the ways to tune AutoNotify if the automatic settings don't quite suit your needs
---
# Settings

Nothing needs changing for notifications to work. Each appliance on the integration's page has settings.

Last of them, in a collapsed *Capabilities* section, is what's known of the appliance: its make and model, how well it's supported, see [Support](../usage/how_it_works.md#support), and what it goes by and does without, such as a robot vacuum with no mop or water tank being taken not to go back to its dock part way through, or one with no sensors of faults having none notified. It's worked out afresh each time, so it says what's being done now, and why a setting might be worth changing:

> Roborock roborock.vacuum.ss07 through Roborock: Supported. Over 5 min after it's back on its dock, since it isn't expected to go back part way through. No sensor of whether it's still cleaning, so a recharge part way through can look like the end. Progress from “My Robot Vac Cleaning progress”. No sensors of faults, so none are notified.

The settings are:

- *Notify Start* and *Notify End* switches
 - the start off and the end on by default
- *Notify phases* switch
  - only for an oven that reports its temperature and the one it's set to, on by default, for "Oven is pre-heated"
- *Notify progress* switch
  - off by default, switch on to get the percentage or ETA regularly notified
- *Notify faults* switch
  - only for a robot vacuum with a sensor of what's wrong with it or its dock, as Roborock's *Vacuum error* and *Dock error*, or of whether it has an error, as the Narwal's *Error*, which is told by its name, such as "Scruffy: Error", since it can't say what's wrong. On by default, to be told of a fault that has lasted 5 minutes, such as "Joey Vac: No dustbin", on its dock or off it, cleared once it's put right
  - not for a low battery, which the vacuum sees to itself. Home Assistant has no such sensor yet for some models, such as the Roborock Q10
- *Notify offline after*
  - minutes the appliance must be unavailable, as when it has dropped off Wi-Fi and its integration can't reach it, before you're told it's offline, such as "Dishwasher is offline since 23:10", and then told when it's back, such as "Dishwasher is back online after 9 h 20 min", in place of the first
  - 0 by default, for none, since an appliance switched off at the wall is offline too. Choose it for one that's always left on, so it can't go quiet without a word
  - a power monitored appliance is offline when its smart plug's power sensor is unavailable
- *Live Activity timer*, and what the *Live Activity shows*
  - The timer counts down the time left, where the appliance reports when it will finish, on by default. Offered for a robot vacuum only where it reports that, as a Roomba through Roomba+ does
  - Tick any of the *Program*, such as "Intensive 70ºC", the *Phase*, such as "Drying" or "Relocating", and the *State*, such as "Paused" or "Returning", all ticked by default
  - Supernotify required for these options
- *Live Activity progress steps*
  - how often the progress bar is updated: every 2%, 5%, 10% or 20%, 5% by default. Only for an appliance that reports its progress, and Supernotify required, see [Live Activity Options](#live-activity-options)
- *Dashboard to open*
  - when a notification or the Live Activity is tapped, a dashboard or one of its tabs, see [Dashboard to Open](#dashboard-to-open)
- *Track maintenance* switch
  - only for an appliance with something to maintain, off until turned on, see [Maintenance](../usage/maintenance.md)
- *Start message*, *End message* and *Notification targets* sections, see [Notification Options](#notification-options)
  - the *End message* section also has, with Supernotify, *Reminder* and *Reminder repeats* (3 by default), see [Buttons on the End Notification](../usage/notifications.md#buttons-on-the-end-notification)
  - and for a robot vacuum, *Goes back part way through* and *Wait on the dock* (600 seconds, 10 minutes, by default), see [Robot Vacuums](../usage/robot_vacuums.md#cycles-and-phases)
- *Maintenance*, *Advanced*, *Capabilities* and *Quirks* sections, collapsed, see [Maintenance](../usage/maintenance.md), [Advanced](#advanced) and [Quirks](#quirks)

## Dashboard to Open

A tap on a notification or the Live Activity opens the dashboard chosen in *Dashboard to open*, or one of its tabs. With none, the app opens wherever it was last. Supernotify is needed for this. For an introduction, see [Dashboards](../usage/dashboards.md).

### The Appliance AutoNotify Dashboard

Appliance AutoNotify offers a dashboard with a tab for each appliance, showing its icon and name, from Home Assistant 2026.12 on. Nothing needs to be built for it:

1. Go to **Settings → Dashboards**, or follow the link in an appliance's settings: [![Open your Home Assistant instance and show your dashboards.](https://my.home-assistant.io/badges/lovelace_dashboards.svg)](https://my.home-assistant.io/redirect/lovelace_dashboards/)
2. Choose **Add dashboard**, and under **Community dashboards**, *Appliance AutoNotify*. It comes titled *Appliances*, which can be changed.

Each appliance's tab has, at the top, badges of what it's doing, as near the same for every appliance as it has something to show:

| Appliance | Badges |
| --- | --- |
| Robot vacuum | the vacuum, its status, battery, cleaning mode, cleaning time, area cleaned, progress and the room it's in |
| Others | their state, stage, program, time taken, progress and when they'll finish, and a battery where they have one |
| Known by its power | the power, its smart plug, and the energy it has used where the plug measures that |

For admins, links to the appliance's device page and to its Appliance AutoNotify settings follow them.

Some appliances have a main card at the top, where one made for them is installed from the Marketplace. Animated Appliance & Energy Cards come first, so every tab looks and works alike. Nothing needs setting up: once a card is installed, the tabs it suits use it the next time the dashboard opens.

| Appliance | Main card | Set up with |
| --- | --- | --- |
| Washer, dryer, washer-dryer, dishwasher or oven known by its power | the animated card of its kind from [Animated Appliance & Energy Cards](https://github.com/skyrotter/ha-appliance-electromenager-cards) | its power, the energy it has used today and its cost at the price set on the *Energy* dashboard, what the last cycle came to, the plug itself where one's chosen, for its power button, and for all but an oven, [*Running* and *To unload*](../usage/how_it_works.md#running-and-to-unload), whose tap on the card is the same as *Finished* |
| Washer, dryer, washer-dryer, dishwasher or oven from its own integration, such as Home Connect | the same animated card | its program, the time left and how far through it is, or for an oven its temperature and what it's set to, with the energy it has used today and its cost where the appliance reports its energy, and for all but an oven, *Cycle* and *To unload*, or for an oven its cycle |
| Robot vacuum | the same pack's animated robot vacuum, in its compact layout, the size and style of the others | the vacuum, for its *Start*, *Pause* and *Dock* buttons, its battery, status, cleaning time and the area cleaned |
| Dreame robot vacuum, through [Dreame Vacuum](https://github.com/Tasshack/dreame-vacuum), without the animated cards | [Dreame Vacuum Map Card](https://github.com/noambergauz/dreame-vacuum-map-card) | the vacuum, the card finding its map |
| Any other robot vacuum, without the animated cards | [Vacuum Card](https://github.com/denysdovhan/vacuum-card) | the vacuum and its battery |

A robot vacuum with none of these cards has a tile with its controls. A vacuum's map isn't shown, other than by the Dreame card, which is made for it: a map can't be relied on to be drawn. A card is known to be installed by its file among the dashboard resources, as the Marketplace adds it, so one installed by hand is found too if its file keeps its name.

Every tab is laid out alike. At the top, the main card, with the maintenance list beside it where *Maintenance* is on, and *Activity*, as on the device page: what the appliance and its entities have done over the last day. On a narrow screen they're one above the other.

The rest of the appliance's entities follow, grouped as on its device page in Settings: *Controls*, such as switches and buttons, then *Sensors*, *Configuration* and *Diagnostic*. Nothing in a badge or the main card is shown again.

So each tab is much like the appliance's device page in Settings, which only admins can open, for everyone in the household.

Taps go to an appliance's own tab without anything being chosen, see [Picked Up Later](#picked-up-later). A tab's address comes from the appliance's entry in Appliance AutoNotify, not its name, so renaming an appliance doesn't break it.

The dashboard is built afresh each time it opens. An appliance added gets its tab at once, one removed loses it, and a newer layout from an upgrade shows straight away. Appliance AutoNotify never writes to a dashboard, so nothing you've changed is ever overwritten.

!!! warning "Taking control"

    The built-in **Take control**, in the dashboard's menu, turns it into an ordinary dashboard with the same cards, for you to edit as you like. That's a one-off copy. Appliances added later get no tab, removed ones keep theirs, and later layouts don't reach it. To get them, add the dashboard again from *Community dashboards*, and delete the old one. Each tab says so too, in small print at the bottom. This stays so until Home Assistant has better ways for an integration to look after a dashboard.

### Choosing a Dashboard or Tab

*Dashboard to open* lists each dashboard, and below it each of its tabs, such as *Home › Kitchen*, so several appliances can share a dashboard with each tap going to the right tab.

- Only tabs with a *URL* of their own, set in the tab's settings, are listed. One without is opened by its position, which changes as tabs are moved
- Dashboards that build themselves as they open, such as *Map*, have no tabs to list, other than the Appliance AutoNotify dashboard, whose tabs Appliance AutoNotify knows, and the Supernotify Cards dashboard, whose *Appliances* tab is listed
- What's chosen is kept as the dashboard and its tab, never as an address. Where to go is worked out each time a notification is sent, and only ever to a dashboard and tab that are there then, so a notification can't be made to open anything else. A tab that's gone falls back to its dashboard, and a dashboard that's gone to none

### Picked Up Later

When an appliance is added, *Dashboard to open* is set to a dashboard named for it, such as "Dishwasher", or for its type, such as "Washing Machine" for a washer, by its title or its path, so long as only one matches.

Until *Dashboard to open* is set or cleared by hand, a dashboard added later is picked up as it's needed:

1. one titled with exactly the appliance's name, so long as only one is
2. or else the appliance's tab on the Appliance AutoNotify dashboard
3. or else the *Appliances* tab of the [Supernotify Cards](https://github.com/lollox80/supernotify-cards) dashboard, which has every appliance on it, unless its `hide` or `views` options leave that tab out

What's picked up is shown in the settings, so it can be seen and changed. Clear it there for a tap to open the app where it was, and nothing is picked up again.

## Notification Options

With *Notify start* or *Notify end* off, that notification isn't sent, but the Live Activity is still opened and closed, silently and on phones only. The dashboard is a choice of those in Home Assistant, never a URL to type in, so a notification can't be made to open anything else.

| Section              | What it does                                                                                 |
| -------------------- | -------------------------------------------------------------------------------------------- |
| Start message        | The title and message sent when the appliance starts, shown as they'll be sent, such as "Dishwasher started". Clear a box to go back to the usual wording. `{program}` is replaced by the program under way, as Home Assistant shows it, such as "Eco 50ºC", and by nothing for an appliance that reports none. `{start_time}` is replaced by the time it started, such as 11:29, here and in the end message, see [What a Cycle Came To](../usage/notifications.md#what-a-cycle-came-to) |
| End message          | The same for when it finishes, such as "Dishwasher is finished", with a line below of what the cycle came to. `{duration}`, `{area}`, `{energy}` and `{cost}` are replaced by how long it ran, the area a robot vacuum cleaned, the energy it used and what that cost, see [What a Cycle Came To](../usage/notifications.md#what-a-cycle-came-to). With Supernotify, also a *Reminder*, see below |
| Notification targets | With Supernotify, *Targets* is the same choice of entities, devices, areas, floors and labels as any Supernotify notification, *Custom targets* is for those outside Home Assistant, such as e-mail addresses or phone numbers, and *Deliveries* limits notifications to those chosen. Leave them empty for Supernotify to choose. Without Supernotify, *Targets* is a choice of notify entities, and left empty means every phone with the Home Assistant app |

## Live Activity Options

What the *Live Activity shows* is whichever of the program, the phase and the state are ticked, each only where the appliance reports it and has something to say:

- **Program**, such as "Eco 50ºC", worth unticking for an appliance that's always on the same one, a dishwasher, say, and worth keeping for one that isn't, such as an oven
- **Phase**, the part of the cycle it's in, such as a pre-rinse, a dryer drying then cooling, an oven pre-heating, or a robot vacuum relocating
- **State**, only when it's more than running, such as paused, waiting for something to be done, or a robot vacuum returning to its dock

Any that says no more than another is left out, such as a vacuum's status of "Returning home" beside its "Returning".

With the timer, the time left counts down on the Lock Screen of an iPhone in place of the message, so what's shown goes in the title beside the name, such as "Dishwasher · Eco 50ºC · Main wash", as much as fits: the program is left out first, then the phase, while the state, there least often and most worth knowing when it is, stays. The message has the progress, such as "40% complete". Turn the timer off to have the name alone as the title, and what's shown in the message, where there's room for all of it.

The *Live Activity progress steps* are how often the progress bar is updated. Each update is a push to every phone, and the Home Assistant app limits how many pushes a phone can be sent in a day, see [the FAQ](../help/faqs.md#will-a-long-cycle-use-up-my-daily-push-notification-limit):

| Steps | Updates of the bar                                                   |
| ----- | -------------------------------------------------------------------- |
| 2%    | Every 1% up to 5% and from 90%, every 2% between                      |
| 5%    | Every 1% up to 5%, every 5% up to 90%, then every 2%, the default     |
| 10%   | Every 10% up to 90%, then 95% and 100%                                |
| 20%   | Every 20% up to 80%, then 90% and 100%                                |

Choose 10% or 20% for fewer pushes, with many appliances or many phones, and 2% for a bar closer to the appliance, as on a short cycle. *Notify progress* still notifies every 10% whatever the steps.

## Quirks

A robot vacuum's settings have a collapsed *Quirks* section, with a switch for each quirk of its integration allowed
for, such as reporting it docked for a moment as it sets off. Switch one off if your vacuum doesn't do it, see
[Capabilities and Quirks](../usage/capabilities_and_quirks.md).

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
