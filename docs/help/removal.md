---
icon: material/cancel
description: Guidance on removing Appliance AutoNotify from Home Assistant
---

# Removing Appliance AutoNotify

1. In *Settings*, *Devices & services*, open *Appliance Auto Notify* and delete *Automatic discovery* first, so the
   appliances aren't found and set up again, then delete each appliance. A cycle it was keeping through restarts is
   deleted with it
2. Remove *Appliance Auto Notify* in Marketplace and restart Home Assistant

It adds no automations, scripts or YAML of its own, so there is nothing else to clear up.
