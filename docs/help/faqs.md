---
tags:
  - faq
  - support
  - help
icon: material/frequently-asked-questions
title: Frequently Asked Questions
description: Answers to common questions, such as an appliance not found or a notification not sent
---
# Frequently Asked Questions

## Why is my appliance not found?

First check whether it has been found but not set up:

- **Offered, not set up.** An appliance whose support is still new, such as an LG ThinQ dishwasher, any Miele appliance, or a Home Connect Local appliance other than a dishwasher, is never set up by itself. Nor is a power monitor found by its name. Look for it as *Discovered* on the *Devices & services* page, and choose *Add*
- **Ignored earlier.** On Appliance AutoNotify's page, choose *Add appliance*. It lists every appliance found and not yet added, ignored ones too, with *new, offered to be added* beside those whose support is new
- **Its status sensor is disabled.** An appliance is found by the sensor of its cycle's state, such as *Operation state*, *Current status* or *Status*, and a disabled entity is ignored. Enable it on the appliance's device page. A Miele appliance also needs its *Program phase* sensor enabled, since every Miele device, a fridge too, has the same status

If it still isn't found, its integration may name its entities or states in a way that isn't known yet. In *Settings*, *Devices & services*, open *Appliance AutoNotify*, and on *Automatic discovery* choose ⋮ then *Download diagnostics*. It lists each device that looks like an appliance but wasn't found to be one, with its make, model, integration, and its entities' keys, options and states. Names, areas and entity ids are left out, since it's meant to be shared. [Open an issue](https://github.com/rhizomatics/appliance_autonotify/issues) asking for the integration to be supported and attach the file.

Meanwhile, an appliance with a smart plug or other power monitor can be added by its power, see [Power Monitored Appliances](../usage/power_monitors.md).

## Why is my appliance notification stuck on *Retrying setup*?

An appliance's entry is set up only once its cycle state sensor is there, or a robot vacuum's vacuum entity. Until then the entry shows *Retrying setup*, and the log says `No cycle state entity found` or `No vacuum entity found`. This is normal for a minute or two while Home Assistant starts and the appliance's own integration connects, so it sorts itself out. If it doesn't:

- Check that the appliance's own integration is loaded and its device is online
- Check that its status sensor, such as *Operation state* or *Current status*, hasn't been disabled. A disabled entity is ignored
- If the appliance has been removed from its integration, a repair in *Settings*, *System*, *Repairs* offers to remove it here too. If it's been added again as a new device, remove the old one, so the new device is found

## Why was nothing sent?

Notifications go through [Supernotify](https://supernotify.rhizomatics.org.uk) if it's installed, and through the notify entities of the Home Assistant app if not.

- `Nothing to notify for …, choose targets in its settings`, also raised as a repair: without Supernotify, no *Targets* are chosen and no phone has the Home Assistant app set up for notifications. Install the app on a phone and sign in, or choose notify entities under *Notification targets* in the appliance's settings
- `No mobile push delivery found for …, Live Activity not updated`: Supernotify has no mobile push delivery, or none left after the *Deliveries* chosen in the appliance's settings, so the Live Activity can't be updated. Add a mobile push delivery to Supernotify, or include it in *Deliveries*
- `Supernotify notification failed for …`: Supernotify raised an error, which follows in the log. Check its configuration
- If there's no warning, check that *Notify start* or *Notify end* is on as wanted. With them off, only the Live Activity is updated, silently, and only on phones
- If the appliance's own entities are *Unavailable*, its integration can't reach it, often because it has dropped off Wi-Fi, so there's nothing to notify of. Reconnect it from its own app. *Notify offline after* tells you when this happens


## Why is the progress bar falling behind the progress in the appliance's own app?

The progress bar of the iPhone Live Activity can fall well behind, such as showing 40% while the appliance is at 74%.

The likely cause is iOS. Progress is sent with `silent: true`, so that the phone doesn't alert every 5%, and the [Companion App](https://companion.home-assistant.io/docs/notifications/live-activities) sends silent updates at a lower priority, which iOS may delay, batch or drop. This is a theory, since it hasn't been tested by sending the updates without `silent`.

Turning on *Notify progress* sends each update as an ordinary notification, without `silent`, so is worth trying if the bar matters more than the interruptions.

A bar that stops changing altogether, after beeping at each update, is a different problem: see [the next question](#why-does-the-live-activity-beep-at-every-update-then-stop-changing).

## Why does the Live Activity beep at every update, then stop changing?

If the iPhone beeps each time the progress changes, the bar is likely to freeze soon after. It then stays on the same percentage and phase till the end, though the cleaning or wash carries on. It may still close at the end, or be left on the Lock Screen.

This is an [issue of the Companion App](https://github.com/home-assistant/iOS/issues/5972), not of the updates. Each new Live Activity has to tell Home Assistant how to reach it. Until it has, Home Assistant sends every update as a fresh start. A start always alerts, even when the update is sent as silent, so each one beeps. When the phone's answer comes late, it can belong to a different Live Activity from the one shown, and the one shown is never updated again.

Appliance AutoNotify, and Supernotify's live actions, send nothing more for 3 minutes after the start, to give the phone time. It has been seen to take over 10 minutes, though, so this doesn't always help. Turning on *Notify progress* doesn't help either, since the notifications have the same problem.

What to do:

- Swipe away a Live Activity left on the Lock Screen, or end it in the Home Assistant app, under Settings → Live Activities
- Check that Live Activities and More Frequent Updates are on for Home Assistant, in the iPhone's Settings
- Force quitting the Home Assistant app before the next cycle may help, by having it register afresh

## Why is the summary in the end notification wrong for my appliance?

The end notification has a line below its message of what the cycle came to, such as `⏱ 50 min · ⚡ 0.74 kWh · 💰 €0.19`. Each part is worked out from what Home Assistant knows of the appliance, so may not be what you'd expect:

- **The time differs from the appliance's own app**. It runs from when the appliance started until it stopped. For a robot vacuum that includes going back to its dock and any trips back part way through, so it's longer than the vacuum's own cleaning time
- **The energy is wrong**. It comes from an energy sensor on the appliance's device, or on its smart plug for a power monitored one. If that sensor measures more than the appliance, such as a plug shared with something else, the energy is wrong too
- **The energy or cost is missing**. The appliance has no energy sensor that adds up, or there's no grid price on Home Assistant's *Energy* dashboard
- **The area is missing**. Only a robot vacuum with a *Cleaning area* sensor, as Roborock has, reports one
- **The line is missing altogether**. The end message has been changed from the usual one, which has the summary, in a release before the summary was added

See [Cycle Totals](../usage/how_it_works.md#cycle-totals) for how each is worked out.

To change what's said, or leave the summary out:

1. Go to **Settings → Devices & services → Appliance AutoNotify**: [![Open your Home Assistant instance and show the integration.](https://my.home-assistant.io/badges/integration.svg)](https://my.home-assistant.io/redirect/integration/?domain=appliance_autonotify)
2. Select the cog beside the appliance to open its settings
3. Open the *End message* section. *Message* shows the message as it will be sent, summary line included
4. Change it, using any of `{name}`, `{program}`, `{start_time}`, `{duration}`, `{area}`, `{energy}` and `{cost}`, then **Submit**

For example:

| To                         | End message                                             |
| -------------------------- | ------------------------------------------------------- |
| Leave the summary out      | `Washer is finished`                                    |
| Keep only the time         | `Washer is finished`<br>`⏱ {duration}`                 |
| Say it in a sentence       | `Washer finished in {duration}, using {energy}`         |
| A line for each            | `Washer is finished`<br>`⏱ {duration}`<br>`⚡ {energy}` |

A placeholder with nothing to say is left out, with the emoji before it, a line at a time, or a part at a time on a line split by ` · `. A placeholder in a sentence leaves the rest of the sentence, so a sentence works best with only what's always known, such as `{duration}`. Clear the box to go back to the usual message, which then follows any later change to it. See [What a Cycle Came To](../usage/notifications.md#what-a-cycle-came-to) for each placeholder.

## Will a long cycle use up my daily push notification limit?

The push service of the Home Assistant app limits how many notifications each phone can be sent in a day, and a silent update of a Live Activity counts as one. Users with their own automations have run out with a single washer cycle of over 5 hours, by updating the phone every time the appliance reported anything.

Appliance AutoNotify sends far fewer. A 6-hour cycle sends about 30 to each phone, the same as a 1-hour one:

- **Progress is sent in steps**, not each time it changes: every 1% up to 5%, every 5% up to 90%, then every 2%, unless other steps are chosen. The Live Activity's timer counts down on the phone by itself, with nothing sent
- **Updates close together are sent once**: each waits 5 seconds, or at most 30, and only the latest is sent. Nothing more is sent in the first 3 minutes, while the Live Activity opens
- **Nothing is sent twice**: an update the same as the last one sent is dropped
- **The rest is a handful per cycle**: the start, each change of what the appliance is doing, such as rinsing then spinning, the end, and any reminders
- **A finish that keeps moving is updated now and then**: an update is sent when the appliance moves its finish time, so its timer stays right, but only for a move of more than 2 minutes or a twentieth of the time left, and a small move waits up to 15 minutes after the last update. A washer that changes its estimate every minute for many hours sends about 45 in all, rather than one a minute. A large move near the end, as a dryer putting its finish back, is sent at once

For fewer still, choose coarser *Live Activity progress steps* in the appliance's settings, such as 20%, see [Live Activity Options](../configuration/settings.md#live-activity-options).

See [What Gets Sent](../usage/how_it_works.md#what-gets-sent) for each notification and update.

## Why are seconds shown as dashes on iPhone?

The time remaining sometimes has dashes in place of the seconds, such as `52:--` or `1:30:--`, on the Lock Screen while the Dynamic Island shows a full countdown at the same moment.

The same finish time is sent however it ends up shown, and the Companion App has no setting for the format of the timer, so this is down to the phone. The likely reason is that the Lock Screen is redrawn less often while it's dimmed or always-on, so drops the seconds. This is also a theory, and nothing has been found that changes it.
