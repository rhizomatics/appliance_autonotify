---
icon: material/dishwasher
description: How Appliance AutoNotify works with kitchen appliances, and guidance on usage
---

# Kitchen Appliances

## Supported Integrations

- **Bosch**, **Neff** and **Siemens**
  - Connected with the Home Assistant [Home Connect](https://www.home-assistant.io/integrations/home_connect/) integration
  - Dishwashers through [Home Connect Local](https://github.com/chris-mc1/homeconnect_local_hass), with its other appliances in beta
- **Samsung**
   - Washers, dryers and dishwashers through [SmartThings](https://www.home-assistant.io/integrations/smartthings/) or [LocalThings](https://github.com/mbillow/localthings)
- **LG**
  - Washers and dryers through [LG ThinQ](https://www.home-assistant.io/integrations/lg_thinq/).
  - Dishwasher support is in beta
- **Miele**
   - Appliances using the [Miele Integration](https://www.home-assistant.io/integrations/miele/), all in beta

Appliances in beta are set up automatically like any other, and labelled *(beta)*, as *Washer - Miele (beta)*, on Appliance AutoNotify's page and wherever they're offered to be added. Disable one there if you'd rather not have its notifications. They will likely function, however if you find an issue, raise a support query with a *Diagnostic Bundle* and it will be addressed - see [Help](../help/index.md) for more info.

Appliances without 'smart' integration can still be notified if they have a power monitor connected, see [Power Monitors](./power_monitors.md)

## Ovens

### Pre-heating

An oven with no timer set has no progress to report, so while it warms up, on any program, the bar is its temperature as a percentage of the one it's set to, and the message is the two of them, such as "Pre-heating, 150 of 200°C", or "Fast pre-heat" in place of "Pre-heating" while that is on.

Once the oven is as hot as asked for, or reports that pre-heating is finished, "Oven is pre-heated" is sent everywhere as a notification of its own, unless *Notify phases* is off. The Live Activity stays until the oven is switched off, and goes straight on to the program and the temperature, such as "Pizza setting, 200°C", updated whenever the temperature has moved by 5 degrees. From then on the oven isn't taken to be warming up again, however its temperature wanders, until it has been off. With a timer set, the bar then goes on to the progress of the program.

All of this depends on Home Connect telling Home Assistant the temperature the oven is set to, as its *Setpoint temperature* entity, or reporting that pre-heating is finished. Neither can be relied on:

- An oven started with its own knobs or buttons, rather than from the Home Connect app or Home Assistant, often leaves *Setpoint temperature* unavailable for the whole cycle, even though Home Connect itself knows it
- Many ovens send *Pre-heat finished* only now and then, or not at all

When neither is there, the oven is shown with its program and temperature as it heats, such as "Hot air, 150°C", with no pre-heating bar and no "Oven is pre-heated" notification. Whether the *Setpoint temperature* entity has a value while the oven is heating shows whether yours is affected.
