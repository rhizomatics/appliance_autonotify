---
icon: material/monitor-dashboard
description: Assign a dashboard to open when a live activity is tapped, use a dashboard automatically built by Appliance AutoNotify, with the recommended optional Animated Appliance & Energy Cards.
---

# Dashboards

When a live activity is tapped on, it can be useful to have a [Home Assistant Dashboard](https://www.home-assistant.io/dashboards/) pop up, which shows more detail on the appliance, its settings and history and some buttons to stop or start etc.

In the configuration for each appliance you can choose a dashboard, and even which tab of the dashboard to open if it's multi-tab. Appliance AutoNotify will automatically select a dashboard if there's a likely match. See [Dashboard to Open](../configuration/settings.md#dashboard-to-open) for how it chooses.

!!! note
    Opening a dashboard from a tap needs [Supernotify](https://supernotify.rhizomatics.org.uk). The dashboards themselves work without it.

## Building a Dashboard

Home Assistant has a built-in dashboard editor, but the fastest way to get going is to let Appliance AutoNotify build one for you, with a tab for each appliance. This needs Home Assistant 2026.12 or later.

In **Settings** / **Dashboards** click the *Add dashboard* button at the bottom right of the page.

![Dashboard Choice](../assets/images/dashboard_choice.png)

From here, you could build your own, or choose *Appliance AutoNotify*, under *Community dashboards*, for the automatic one. Choose if it should go into the sidebar and you're done.

![Example with Robot Vacuum](../assets/images/dashboard_robovac.png)

The automatically created dashboards follow a similar layout to the (admin only) device page in Home Assistant, with an appliance card (if installed), an *Activity* history, and the entities bundled into *Controls*, *Sensors*, *Configuration* and *Diagnostic*. See [The Appliance AutoNotify Dashboard](../configuration/settings.md#the-appliance-autonotify-dashboard) for exactly what's on each tab.

## Appliance Cards

The dashboards look much better when you install the [Animated Appliance & Energy Cards](https://github.com/skyrotter/ha-appliance-electromenager-cards) from the Home Assistant Marketplace. These will be detected automatically and included on each dashboard tab where there's a match.

Without them, robot vacuums can use two other popular cards, also picked up automatically if installed: [Dreame Vacuum Map Card](https://github.com/noambergauz/dreame-vacuum-map-card) for Dreame vacuums, and [Vacuum Card](https://github.com/denysdovhan/vacuum-card) for any other.

## Changing the Dashboard

You have a choice - let Appliance AutoNotify keep the dashboard updated as appliances change, or as it's enhanced - or edit the dashboards yourself and keep them up to date.

To edit it yourself, choose **Take control** from the dashboard's menu. This makes a one-off copy, so appliances added later get no tab, removed ones keep theirs, and later improvements to the layout don't reach it.

If you edit your own and want to go back to the automatic one, recreate it using the *Add dashboard* button, and delete the old one.
