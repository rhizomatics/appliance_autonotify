---
icon: material/view-dashboard-outline
description: "A dashboard for each appliance, offered under Home Assistant's Community dashboards, and opened when a notification is tapped."
---

# RFC 0001 - Appliance Dashboards

**Status**: Implemented in 1.3.0, 2026-12-14, but for the device page for admins, which waits on Supernotify.
**Source**: [issue #93](https://github.com/rhizomatics/appliance_autonotify/issues/93).

A tap on a notification or Live Activity should open a page about that appliance, without the user having to build
one first. Today a tap opens whichever dashboard is chosen under *Dashboard to open*. That is either picked by hand
or matched once, when the appliance is set up, to a dashboard named for the appliance or its type. Otherwise the
app opens wherever it was last.

## Approach

- **Offered, not created**. Appliance AutoNotify registers a *dashboard strategy*, a piece of frontend code that
  builds a dashboard each time it opens. Home Assistant lists it under **Settings → Dashboards → Add dashboard →
  Community dashboards**, and the user adds it from there. This is what
  [Home Assistant REPL](https://homeassistant-repl.rhizomatics.org.uk/usage/dashboard/) already does.
- **Public API only**. A custom integration has no public way to create a dashboard: the dashboards collection is
  kept inside lovelace's own setup, and only core uses it, for its Map dashboard. Reaching it any other way, or
  writing to `.storage`, could break with any release, and goes against the
  [Home Assistant alignment policy](https://hq.rhizomatics.org.uk/policies/hass-alignment/).
- **Never written to**. The integration never writes to a dashboard, so nothing the user has changed is ever
  overwritten. With the built-in **Take control**, Home Assistant replaces the strategy with an ordinary dashboard
  holding the same cards, which is then the user's to edit.
- **The device page for everyone**. Each tab is meant as a version of the appliance's device page in Settings,
  which only admins can open, for the whole household, with some tweaks for appliances: badges of what it's doing
  at the top, a better main card where there's one, such as Vacuum Card for a robot vacuum, its entities grouped as
  the device page groups them, and its Activity.
- **A tab for each appliance**. Each appliance gets its own tab, or *view*, built from the appliance's own device and
  the Appliance AutoNotify device linked to it. A view has its own URL, `/<dashboard>/<view>`, so a tap can open the
  right tab and one dashboard can serve every appliance, with no clutter of one dashboard per appliance in the
  sidebar.
- **A link to where it's added**. The appliance's settings screen links to **Settings → Dashboards**
  (`/config/lovelace/dashboards`), where *Add dashboard* is. The docs do the same with a
  [My Home Assistant](https://my.home-assistant.io/) link. Neither can open the *Add dashboard* dialog itself.
- **Default Name and Icon**. Use ability added in 2026.12 to preload defaults for the Add Dashboard dialog

## Keeping Up With Appliances

While the dashboard is still the strategy, it is built afresh each time it opens. An appliance added or removed gets or loses its tab the next time anyone opens it, and a newer layout from an upgrade shows at once. There's nothing to remove when an appliance goes, so the issue's repair for a dashboard left behind isn't needed.

Once the user takes control, it is a one-off copy. New appliances get no tab, removed ones leave theirs behind, and later layouts never reach it. To get them, add it again from *Community dashboards* and delete the old one. This stays so until Home Assistant itself has better ways to manage dashboards automatically. The docs must say so plainly, where they describe taking control - make sure this is visible in small text on the dashboard.

## Choosing Where a Tap Goes

- **Dashboard and tab**. *Dashboard to open* lists each dashboard, and under each one its tabs, so a user can put several appliances on one dashboard and send each tap to the right tab. Tabs come from the dashboard's views: for dashboards kept by Home Assistant or in YAML, read from its saved config by their title and `path`. For an Appliance AutoNotify dashboard still on its strategy, Appliance AutoNotify works the tabs out itself, since it names them.
- **URLs always computed**. Settings store the dashboard and the tab's path, never a URL. The URL is worked out each
  time a notification is sent, and only for a dashboard and tab that exist then. That keeps the rule that a tap
  never goes to a URL of anyone's making. A tab that has gone falls back to its dashboard.
- **Stable tab paths**. The strategy names each appliance's tab from its config entry, not its name, so renaming an
  appliance doesn't break the link. A tab with no `path` of its own can only be reached by its position, which
  changes when tabs are reordered, so tabs with paths are preferred.
- **Matching later**. Today a dashboard is matched once, as the appliance is set up. In addition, while the user has
  never set *Dashboard to open*, a dashboard added later whose title is exactly the appliance's name is picked up.
  That needs a record of whether the user has set the choice, or cleared it, so a deliberate *none* is never
  overridden.

## Device Page for Admins

As an opt-in, admin users can have a tap open the appliance's device page (`/config/devices/device/<id>`) in Home
Assistant's settings, while everyone else in the household gets the appliance dashboard. The device page is
admin-only, so it can never be the only choice. It needs the tap to differ by recipient, from their person, user and
whether that user is an admin, which Supernotify would have to support.

## Scope

- **Home Assistant 2026.12 on**. That's where *Community dashboards* fills in a strategy's title and icon. Most users
  will be there, and the orjson problem is moving them to 2026.12.2 anyway. On earlier releases the strategy isn't
  registered and taps work as they do now, so the minimum version stays where it is.
- **English only**. The dashboard's headings and text are in English. Entity names are still translated, as Home
  Assistant gives them.
- **Not unit tested**. The strategy is JavaScript, outside pytest and the coverage figure. It could later be tested
  in a test environment along with the rest of the integration.
- **Manifest**. `http` and `frontend` are added to `after_dependencies`, rather than `dependencies`, as Home
  Assistant REPL does: they're there on any Home Assistant with a frontend to show a dashboard in, and the strategy
  isn't registered where there's none, so they needn't be forced on, nor on every test.
- **Docs**. *Dashboard to open* in [Settings](../../configuration/settings.md) is rewritten: the Community dashboard,
  choosing a tab, matching later, taking control and its caveat, and the device page for admins.

## Decisions

The open questions, as settled for 1.3.0:

- **One dashboard per appliance**. One dashboard, with a tab each. A tap goes to the appliance's own tab while
  *Dashboard to open* has never been set, as the second choice of *Matching later*, after a dashboard titled with
  the appliance's name, so there's no need for an entry per appliance. That could still come later.
- **Reading tabs**. Through lovelace's dashboard objects in `hass.data`, by their `async_load`, as `dashboards.py`
  already did for titles. It's read-only, and anything that can't be read has no tabs.
- **Telling a change apart**. Checked each time a notification is sent, so nothing is written to the settings, and
  what's picked up is always what's there now. The settings show it, so clearing it there is the deliberate *none*,
  recorded as `dashboard_chosen`. Entries from before have no record, so are taken as never set.
- **Supernotify Cards**. Its dashboard, strategy `custom:supernotify`, has an *Appliances* tab, path `appliances`,
  with every appliance on it, from its 0.91.0, while there's an appliance and unless its `hide` or `views` leave it
  out. It's third in *Matching later*, after the Appliance AutoNotify dashboard, and its tab is offered in
  *Dashboard to open*. It finds appliances with `config_entries/get`, which isn't admin-only, so the tab is there
  for everyone a tap is sent to. Read from its source, not yet checked against a home's saved dashboard.
- **Strategy data**. The strategy asks `appliance_autonotify/appliances`, a websocket command open to any user,
  for the appliances and their devices, so the tab paths are worked out in one place, in Python, for both the
  strategy and the URL of a tap.

Main cards, as settled since:

- **Which cards** (2026-12-18, #133). The Animated Appliance & Energy (électroménager) cards are the first choice for
  every appliance, robot vacuums included (its robot vacuum, in the compact layout), so the tabs look and behave
  alike. Dreame Vacuum Map Card and Vacuum Card are only fallbacks without them. Another card is worth adding only if
  it covers something that pack doesn't.
- **What a card must be** (2026-12-18). The dashboard is made for the whole household, so a main card must look right
  among Home Assistant's own cards and need no hand configuration: it has a visual editor, works in a sections view,
  not only in its README's YAML, and is likely to be installed, judged by GitHub stars, never downloads
  ([Home Assistant Alignment](https://hq.rhizomatics.org.uk/policies/hass-alignment/)). Turned down: the Home Connect
  Dishwasher and Oven cards (old-style YAML only), another Home Connect card pack (its own UI, which wouldn't fit most
  dashboards), Dishwasher Card (no stars) and a SmartThings laundry card (two stars, one Samsung model).
- **Running and To Unload for the cards** (2026-12-21, #140). The électroménager cards look up the *Running* and
  *To unload* entities themselves, by their keys `running` and `to_unload` and the platform `appliance_autonotify`
  (skyrotter/ha-appliance-electromenager-cards#1006 and #1017), on the appliance's own device. The keys are promised
  stable, so they don't change without telling that project.

## Open Questions

- **Tap by recipient**. Can Supernotify send a different `url` or `clickAction` to each recipient, as the device page
  for admins needs? Not yet, so the device page is left for a later release. Meanwhile each tab has a link to the
  device page for admins.
