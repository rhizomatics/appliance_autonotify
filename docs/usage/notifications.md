---
icon: material/message
description: How notifications work and how to tune them
---

# Notifications

Nothing is polled: notifications go out as the appliance's own entities change. Their usual wording, and their buttons, are in the language of Home Assistant where there's a translation (English, Chinese, Dutch, French, German, Hindi, Italian, Polish and Spanish), such as "Spülmaschine ist fertig", and in English for any other. See [What Gets Sent](how_it_works.md#what-gets-sent) for each notification and Live Activity update, with and without Supernotify.

## What a Cycle Came To

The end message can say how long the cycle ran, the energy it used and what that cost, by putting these in it, in the *End message* section of the appliance's settings:

| Placeholder    | Replaced by                                                   | Needs                                                                       |
| -------------- | ------------------------------------------------------------- | --------------------------------------------------------------------------- |
| `{start_time}` | When it started, such as "11:29", in Home Assistant's time zone. In the start message too | Nothing                                          |
| `{duration}`   | How long it ran, such as "1 h 40 min"                         | Nothing                                                                     |
| `{energy}`     | The energy it used, such as "0.74 kWh"                        | An energy meter on the appliance, or on its smart plug for one that's power monitored |
| `{cost}`       | What that energy cost, such as "€0.19"                        | The meter, and a grid price set on Home Assistant's *Energy* dashboard, as a number or an entity |

For example, an end message of

```text
📌 {name} is finished
⏱ {duration}
⚡ {energy}
💰 {cost}
```

is sent as

```text
📌 Washer is finished
⏱ 50 min
⚡ 0.74 kWh
💰 €0.19
```

Each is replaced by nothing where it isn't known, such as the energy of an appliance with no meter, and a line left with nothing but its emoji, as "⚡" would be, is left out altogether. So is an energy or cost that rounds to nothing, such as 0.004 kWh. A reminder of the end says the same again, and so does one sent after Home Assistant has restarted.

The duration is written in the language of Home Assistant, such as "1 Std. 40 Min." in German, and the cost in its currency, written as the language writes it, such as "$0.45" or "0,45 €". See [Cycle Totals](how_it_works.md#cycle-totals) for how each is worked out.

## Buttons on the End Notification

With Supernotify, the end notification has buttons:

| Button         | What it does                                                                                 |
| -------------- | -------------------------------------------------------------------------------------------- |
| Finished       | Acknowledges and clears the notification, and stops any reminder                                              |
| Remind Later   | Sends the end notification again later, after the *Reminder* minutes or, with none set, 30   |
| Switch Off     | Only for a power monitored appliance with a *Smart plug* chosen, and the *Switch Off button* setting left on. Switches it off, unless a new cycle has started since |

With a *Reminder* set in the *End message* section, the end notification is sent again after that many minutes, up to the *Reminder repeats* times, 3 unless changed, until *Finished* is pressed or the next cycle starts. Supernotify adds the buttons of its own scenarios after these, and Android shows only the first 3.
