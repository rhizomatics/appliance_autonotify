---
description: >-
  Automatic notifications for household appliances in Home Assistant, with no automations or YAML: told when a cycle
  starts, a Live Activity with progress and time left while it runs, and told when it finishes.
---

# Appliance AutoNotify

[![Rhizomatics Open Source](https://img.shields.io/badge/rhizomatics%20open%20source-lightseagreen)](https://github.com/rhizomatics) [![managed by hq](https://raw.githubusercontent.com/rhizomatics/hq/main/assets/badge-managed-by-hq.svg)](https://hq.rhizomatics.org.uk/) [![Home Assistant Marketplace][marketplacebadge]][marketplace] [![Quality scale: Platinum (self-assessed)](https://img.shields.io/badge/quality%20scale-platinum%20(self--assessed)-d4a017)](https://github.com/rhizomatics/appliance_autonotify/blob/main/custom_components/appliance_autonotify/quality_scale.yaml)
[![Github Deploy](https://github.com/rhizomatics/appliance_autonotify/actions/workflows/deploy.yml/badge.svg?branch=main)](https://github.com/rhizomatics/appliance_autonotify/actions/workflows/deploy.yml)
![Coverage](https://raw.githubusercontent.com/rhizomatics/appliance_autonotify/refs/heads/badges/badges/coverage.svg)
![Tests](https://raw.githubusercontent.com/rhizomatics/appliance_autonotify/refs/heads/badges/badges/tests.svg)

<img src="assets/images/icon.png" width="128" height="128" alt="Appliance AutoNotify logo">
Automatic notifications for household appliances in Home Assistant, with no automations or YAML.

When a dishwasher, washing machine, oven or other appliance starts a cycle, you're told it started, your phone shows a [Live Activity](https://companion.home-assistant.io/docs/notifications/live-activities) with progress and time remaining while it runs, and you're told when it finishes, and if you like, how long it ran, the energy it used and what that cost.

![Live Activity for a dishwasher at 30%, with 2:06:03 left](assets/images/dishwasher_progress.png)

!!! tip "Quick Start"
    Use the [Quick Start](configuration/quick_start.md) to get it up and running in your home.

Appliance AutoNotify can automatically build appliance dashboards for Home Assistant, that have all the controls and diagnostics available, and recommends [Animated Appliance & Energy Cards](https://github.com/skyrotter/ha-appliance-electromenager-cards) which are automatically used if installed. Dashboards are opened when someone taps on the live activity, which needs [Supernotify](https://supernotify.rhizomatics.org.uk). See [Dashboards](usage/dashboards.md).

## Supported Appliances

### Automatically Discovered and Configured

- [Home Connect](https://www.home-assistant.io/integrations/home_connect/)
- [Home Connect Local](https://github.com/chris-mc1/homeconnect_local_hass)
- [Vacuum Integration](https://www.home-assistant.io/integrations/vacuum/)
- [SmartThings](https://www.home-assistant.io/integrations/smartthings/)
- [LocalThings](https://github.com/mbillow/localthings)
- [LG ThinQ](https://www.home-assistant.io/integrations/lg_thinq/).
- [Miele Integration](https://www.home-assistant.io/integrations/miele/)
- [PrusaLink](https://www.home-assistant.io/integrations/prusalink/), for Prusa 3D printers

!!! note
    Some appliance types are still in beta for some integrations, since there hasn't been enough confirmation yet of them working fully: LG ThinQ dishwashers, every Miele appliance, Home Connect Local appliances other than dishwashers, and Roomba vacuums through Roomba+. These are set up automatically like any other, and labelled *(beta)* wherever they're listed, such as *Washer - Miele (beta)*. See [Kitchen Appliances](usage/kitchen_appliances.md#supported-integrations) and [Robot Vacuums](usage/robot_vacuums.md#supported-integrations) for more details.


### Manually Added

- **Power Monitors**
  - Use these to monitor any appliance - even an ancient one can drive a Live Activity on a phone based on power usage.
    - More information at [Power Monitors](usage/power_monitors.md)

### Others

See [New Integrations](usage/how_it_works.md#new-integrations).

Any other appliance can be added by hand if it has a power monitor, such as a smart plug, and there's an option to submit your appliance data to the developers to help get it supported.

![Live Activity for an oven on its pizza setting, pre-heating, 164 of 200°C](assets/images/pizza_time.png)

### Choosing Appliances Yourself

Turn *Set up appliances automatically* off, on the first screen or later from the settings of *Automatic discovery*, and appliances are instead offered as *Discovered* on the *Devices & services* page. Choose *Add* to set one up, or *Ignore* on any you don't want.

See the [Usage](usage/index.md) for more information on different categories of appliances.

[Capabilities and Quirks](usage/capabilities_and_quirks.md) records what each integration really reports for robot vacuums and kitchen appliances, useful for your own automations and dashboard cards too.

!!! tip "Works well with"
    Appliance AutoNotify's own dashboard gives each appliance a tab, and uses these dashboard cards from the Marketplace where they're installed, with nothing to set up:

    - [Animated Appliance & Energy Cards](https://github.com/skyrotter/ha-appliance-electromenager-cards), first choice, for an animated washer, dryer, washer-dryer, dishwasher, oven or robot vacuum, whether known by its power or from its own integration
    - without them, [Dreame Vacuum Map Card](https://github.com/noambergauz/dreame-vacuum-map-card) for a Dreame robot vacuum and its map, and [Vacuum Card](https://github.com/denysdovhan/vacuum-card) for any other robot vacuum

    See [The Appliance AutoNotify Dashboard](configuration/settings.md#the-appliance-autonotify-dashboard).

## Help

- [FAQs](help/faqs.md): an appliance not found, stuck on *Retrying setup*, nothing sent, and iPhone Live Activity quirks
- [Troubleshooting](help/troubleshooting.md): repairs, logs and diagnostics
- [Known Limitations](help/troubleshooting.md#known-limitations)

## Other Apps from Rhizomatics

- [Camera AutoNotify](https://camera-autonotify.rhizomatics.org.uk) - Instant notifications for Frigate (and other camera systems coming) with no config, no blueprints, no YAML, no automations.
- [AutoArm](https://autoarm.rhizomatics.org.uk) - Automatically arm and disarm Home Assistant alarm control panels using physical buttons, presence, calendars, sun and more
- [Remote Logger](https://remote-logger.rhizomatics.org.uk) - OpenTelemetry (OTLP) and Syslog event capture for Home Assistant
- [Supernotify](https://supernotify.rhizomatics.org.uk) - Unified notification for easy multi-channel messaging, including powerful chime and security camera integration.

[marketplace]: https://www.home-assistant.io/integrations/marketplace
[marketplacebadge]: https://img.shields.io/badge/Home%20Assistant-Marketplace-blue.svg
