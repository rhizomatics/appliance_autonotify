---
title: Quick Start
icon: material/rocket-launch
description: Quickly install and get operational
---

# Quick Start

## What You Need

- Home Assistant 2026.7 or later
- Any one of:
  -  appliance set up with the Home Connect, Home Connect Local, SmartThings, LocalThings, LG ThinQ or Miele integration
  -  Prusa 3D printer set up with the PrusaLink integration
  -  robot vacuum of any make
  -  power monitor
- [Supernotify](https://supernotify.rhizomatics.org.uk) installed from Marketplace,
  - Needed for Live Activities and for anything beyond a plain notification.
  - Optional, however without Supernotify, it only sends a start and an end notification, to every phone with the Home Assistant app unless you choose other notify entities.
- Home Assistant companion app installed on an Apple mobile device, minimum iOS 17.2, or on an Android one, where a
  [Live Update](https://companion.home-assistant.io/docs/notifications/live-activities) needs Android 16 or later, and earlier versions show an ordinary notification with a progress bar.


## Installation

[![Open in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=rhizomatics&repository=appliance_autonotify&category=integration)

1. Use the button above, or in Home Assistant Marketplace (previously *HACS*) search for *Appliance AutoNotify* and restart Home Assistant
   - Appliance AutoNotify is in the default marketplace catalogue, so no need to add any custom repository
2. In *Settings*, *Devices & services*, choose *Add integration* and pick *Appliance AutoNotify*
3. Leave *Set up appliances automatically* on, and submit

That's all. Every appliance with a cycle Home Assistant reports is set up straight away, and so is any you add later. Each is listed on the integration's page, alongside *Automatic discovery*, and notifies with no further settings.

That includes appliances whose support is in beta, such as an LG ThinQ dishwasher or any Miele appliance, which are labelled *(beta)*, as *Washer - Miele (beta)*.

The exception is power monitors, since there's no knowing for sure what's plugged into them. One named for an appliance is offered as *Discovered* on the *Devices & services* page, to choose *Add*, and any other can be added by hand.

To stop the notifications for an appliance, disable it rather than delete it, since a deleted appliance is found and set up again.

!!! tip
    If you have 'non-smart' appliances, read the [Power Monitors](../usage/power_monitors.md) to understand how these can be integrated.


## Appliance Not Found?

First look for it as *Discovered* on the *Devices & services* page, or under *Add appliance* on Appliance AutoNotify's page. If it isn't there, see the [Appliance Not Found?](../help/faqs.md#why-is-my-appliance-not-found) FAQ, and download the diagnostics of *Automatic discovery* to attach to an issue.
