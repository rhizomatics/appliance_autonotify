---
icon: material/view-dashboard-outline
description: "A dashboard for each appliance, offered under Home Assistant's Community dashboards, and opened when a notification is tapped."
---

# RFC 0001 - Appliance Dashboards

**Status**: Proposed, 2026-12-13.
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
- **A tab for each appliance**. Each appliance gets its own tab, or *view*, built from the appliance's own device and
  the Appliance AutoNotify device linked to it. A view has its own URL, `/<dashboard>/<view>`, so a tap can open the
  right tab and one dashboard can serve every appliance, with no clutter of one dashboard per appliance in the
  sidebar.
- **A link to where it's added**. The appliance's settings screen links to **Settings → Dashboards**
  (`/config/lovelace/dashboards`), where *Add dashboard* is. The docs do the same with a
  [My Home Assistant](https://my.home-assistant.io/) link. Neither can open the *Add dashboard* dialog itself.

## Keeping Up With Appliances

While the dashboard is still the strategy, it is built afresh each time it opens. An appliance added or removed gets
or loses its tab the next time anyone opens it, and a newer layout from an upgrade shows at once. There's nothing to
remove when an appliance goes, so the issue's repair for a dashboard left behind isn't needed.

Once the user takes control, it is a one-off copy. New appliances get no tab, removed ones leave theirs behind, and
later layouts never reach it. To get them, add it again from *Community dashboards* and delete the old one. This
stays so until Home Assistant itself has better ways to manage dashboards automatically. The docs must say so
plainly, where they describe taking control.

## Choosing Where a Tap Goes

- **Dashboard and tab**. *Dashboard to open* lists each dashboard, and under each one its tabs, so a user can put
  several appliances on one dashboard and send each tap to the right tab. Tabs come from the dashboard's views: for
  dashboards kept by Home Assistant or in YAML, read from its saved config by their title and `path`. For an
  Appliance AutoNotify dashboard still on its strategy, Appliance AutoNotify works the tabs out itself, since it
  names them.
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
- **Manifest**. `http` and `frontend` are added to `dependencies`, to serve the strategy and load it into the
  frontend.
- **Docs**. *Dashboard to open* in [Settings](../../configuration/settings.md) is rewritten: the Community dashboard,
  choosing a tab, matching later, taking control and its caveat, and the device page for admins.

## Open Questions

- **One dashboard per appliance**. A strategy added from *Community dashboards* gets no options, so it can't be told
  which appliance it is for, short of editing its YAML. That gives everything on one dashboard with a tab each.
  Should the strategy instead list one entry per appliance, such as *Appliance AutoNotify: Dishwasher*, titled with
  the appliance's name so that matching later picks it up? The appliances would need to be known when the list is
  drawn.
- **Reading tabs**. A dashboard's saved views are read through lovelace's dashboard objects in `hass.data`, as
  `dashboards.py` already does for titles. That's read-only, but it isn't a formal public API either.
- **Telling a change apart**. Picking up a later dashboard needs a signal that one was added. Either the
  `panels_updated` event, or checking each time a notification is sent.
- **Tap by recipient**. Can Supernotify send a different `url` or `clickAction` to each recipient, as the device page
  for admins needs?
