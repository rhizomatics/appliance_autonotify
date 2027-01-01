---
icon: material/compass-outline
title: Design Principles
description: Guiding principles for the design and implementation of Appliance AutoNotify, including what it intentionally does not do.
---

## Home Assistant Integration

Follow the [policy from HQ on Home Assistant usage](https://hq.rhizomatics.org.uk/policies/hass-alignment/).

## AutoNotify vs Supernotify

Logic and config belongs in AutoNotify where it's unique to the domain.

Any logic that is specific to appliance types, or integration platforms like Home Connect, should not be in Supernotify.

### Pass the Facts On

AutoNotify passes what it knows as facts to Supernotify as `data` on each `supernotify.notify` call, such as the appliance details, phase, state, ETA, priority and manually selected scenarios.
Supernotify's scenario conditions can then
match those facts, as `notification_data`, when deciding how a notification is delivered
rather than matching the wording of the message, which changes with phrasing
and with translation.

Supernotify needs no knowledge of what the facts mean, so this keeps domain logic out of it while still letting delivery depend on the domain.

## Automatic Discovery

With *Set up appliances automatically* on, every appliance found is set up without asking.

- **Beta appliances too, clearly labelled**. Support that's yet to be tried with a real appliance is no reason to hold
  one back, but it's labelled *(beta)* wherever it's found or listed, its entry's title included (maintainer,
  2027-01-01). Up to 1.7 they were only offered.
- **Local before cloud, in beta or not**. An appliance found through two integrations is set up through the one on the
  local network, even where its support is in beta and the cloud's isn't, as for a washer through Home Connect Local
  and Home Connect. The cloud one is still listened to while the local one can't be heard from (maintainer, 2027-01-01,
  [#170](https://github.com/rhizomatics/appliance_autonotify/pull/170)).
- **Never a power monitor**. What's behind one isn't known, and its name is only a guess, so it's offered where it's
  named for an appliance, and otherwise added by hand.

## Appliance Dashboard

Each tab of the appliance dashboard is the appliance's device page in Settings, which only admins can open, made for
everyone in the household, with some limited tweaking for appliances.

- **Follow the device page**. Its entities are grouped as the device page groups them, with the same rules and
  section names (*Controls*, *Sensors*, *Configuration*, *Diagnostic* and the rest) and its *Activity*, so it looks
  and behaves as Home Assistant does, and changes with it. Admins get links to the device page and the settings.
- **Tweak only for appliances**. What's added is what an appliance needs that a device page doesn't have: badges of
  what it's doing at the top, the same set for every appliance as near as it has something to show, and a better
  main card where one is installed, such as Vacuum Card for a robot vacuum, never one it must have.
- **One source of what an entity does**. Which entity is the state, the program or the progress comes from the
  integration's Python, as the notifications use it, never worked out again in the dashboard's JavaScript.
- **Never written to**. It's a dashboard strategy, built afresh each time it opens, and the integration never writes
  to a dashboard, see [RFC 0001](rfcs/rfc0001_appliance_dashboards.md).
