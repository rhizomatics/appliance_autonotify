# 1.8.2
## ✨ Enhancements
- Prusa 3D printers, through Home Assistant's PrusaLink integration, are found and set up automatically: told when a print starts and finishes, with its file name, progress and finish time on the Live Activity. A print that's stopped, or fails, closes the Live Activity with no end notification. Thanks to @rdbahm (#175)
  - A power monitor named for a 3D printer is now offered as *Discovered*, as one named for a washing machine is
- Each notification of a cycle takes the place of the last one on a TV with Herald, in a browser with HTML5, with ntfy, and in Home Assistant's own notifications, so there's one for the washer that goes from started to finished, rather than one for each. Needs Supernotify v2.23.0 or later. Phones and speakers are as before. See [Replacing the Last Notification](https://appliance-autonotify.rhizomatics.org.uk/usage/how_it_works/#replacing-the-last-notification)

# 1.8.1
## 🐛 Fixes
- Diagnostics of automatic discovery can be downloaded where another integration, such as Bond, identifies a device by more than a domain and an id. The download failed with *500 Internal Server Error* (found from #174). Finding appliances, and setting up a robot vacuum, allow for such a device too

# 1.8.0
## ✨ Enhancements
- Every appliance found is now set up automatically, including those whose support is in beta, which were only offered as *Discovered* before: LG ThinQ dishwashers, every Miele appliance, and Home Connect Local appliances other than dishwashers
  - They're clearly labelled, as *Washer - Miele (beta)*, on Appliance AutoNotify's page, on its first screen, under *Add appliance* and as *Discovered*. The label goes once that type of appliance has been seen to work, and a title you've given an entry yourself is kept
  - Beta means support hasn't yet been tried with a real appliance of that type, so its notifications may come at the wrong time or not at all. A repair asks how its first cycle went. Disable its entry if you'd rather not have them
  - Roomba vacuums through Roomba+, already set up automatically, are now labelled *(beta)* too, until they've been seen to work
  - On upgrading, any still waiting as *Discovered* are set up. Those you've ignored stay ignored, and with *Set up appliances automatically* off, all are still only offered
  - Power monitors are still only offered, or added by hand, since what's plugged into them isn't known for sure
## 📝 Other changes
- Now named *Appliance AutoNotify* in Home Assistant and the Marketplace too, as it already was on the docs site, rather than *Appliance Auto Notify*. Nothing to change: entities, settings and actions keep their names

# 1.7.1
## 🔧 Changes
- Tabs on the Appliance AutoNotify dashboard show each appliance's name beside its icon, rather than only the icon
- No warning in Home Assistant's log, from 2027.1, about a deprecated constant of the sensor integration

# 1.7.0
## ✨ Enhancements
### Simplified Config
- The configuration page is now much more compact and less confusing, and now parallel devices are only created where appliances don't have one, as is the case for power monitors.
### Animated Appliance Cards integration
- Each appliance has a *Cycle* binary sensor, shown as *Running* or *Not running*, and a washer, dryer, washer-dryer or dishwasher a *To unload* switch, for dashboard cards and automations (skyrotter/ha-appliance-electromenager-cards#1006)
  - *To unload* is on from the end of a finished cycle until it's seen to. Switching it off, as by a tap on a card, is the same as *Finished* on a phone: the end notification is cleared everywhere and its reminders stop. *Finished* switches it off too
  - [Animated Appliance & Energy Cards](https://github.com/skyrotter/ha-appliance-electromenager-cards) find both on the appliance's device with nothing to set up, from its release with #1017, and the Appliance AutoNotify dashboard gives them to its washer, dryer, washer-dryer and dishwasher cards
  - See [Running and To Unload](https://appliance-autonotify.rhizomatics.org.uk/usage/how_it_works/#running-and-to-unload)
## 🔧 Changes
- An appliance watched through its own integration, such as a Home Connect dishwasher, no longer has a device of Appliance AutoNotify's beside its own: its entities, *Support* included, are on its own device, keeping their entity ids. A power monitored appliance keeps its device, connected via the plug, now on every supported Home Assistant release
- An appliance watched through its own integration is listed in Settings as its name and the integration, such as *Jill - Roborock* or *Dishwasher - Home Connect Local*, now it has no device of its own listed beneath to say what it is. A title you've given an entry yourself is kept
- *Add appliance* on Appliance AutoNotify's page, which said *Add service*, lists every appliance found and not yet added, an ignored one too, as *Jill - Roborock*, as well as *Power monitored appliance* to set one up by hand, which was all it offered before
- The *Support* sensor is now *Notification support*, so it says what it is among the appliance's own entities. Its entity id is kept
## 🐛 Fixes
- No warning in Home Assistant's log from 2026.12 that Appliance AutoNotify reads a device's deprecated `config_entries`, asking for a bug report
- An appliance's dashboard tab no longer repeats as badges what its main card already shows, such as a dishwasher's state, program, progress and finish time, or a robot vacuum's status, battery, cleaning time and area, which on a phone pushed the card down the screen (#137)

# 1.6.1
## 🐛 Fixes
- A voice assistant, such as Alexa, announces only the end, "Dishwasher is finished", without the summary of time taken, area, energy and cost, which is no use read out. Phones and other deliveries still get the summary. Sent as Supernotify's `spoken_message`, only where the end message has a summary

# 1.6.0
## ✨ Enhancements
- With Supernotify v2.22.0 or later, notifications and the start of each Live Activity say where they came from, as Supernotify's new `source`: Appliance AutoNotify, the appliance's name and the entity that says it's running, or the power sensor of a power monitored appliance
  - Supernotify keeps it in its archive, shows it in `live_status`, and gives it to conditions as `notification_source`, so a scenario can pick out appliance notifications without matching their text
  - Never sent with an older Supernotify, which would refuse it on a Live Activity, or pass it on to the transports
  - See [Saying Where a Notification Came From](https://supernotify.rhizomatics.org.uk/latest/usage/notifying/#saying-where-a-notification-came-from)
- The end notification now has a summary of the cycle by default: the time taken, floor space cleaned, energy used and its cost, each where the appliance reports it (#121)
  - The new `{area}` placeholder gives a robot vacuum's floor space cleaned, in m² or ft² as Home Assistant's unit system has it
  - Only in the end notification, not on the Live Activity as it closes
  - An end message you've already changed is kept as it is. See [the FAQ](https://appliance-autonotify.rhizomatics.org.uk/help/faqs/#why-is-the-summary-in-the-end-notification-wrong-for-my-appliance) for changing the summary
- Appliance dashboards now automatically use the lovely [Animated Appliance & Energy Cards](https://github.com/skyrotter/ha-appliance-electromenager-cards) where installed, for washers, dryers, washer-dryers, dishwashers, ovens and robot vacuums
  - Both for appliances with a power monitor, and those reported through their own integration, such as a Home Connect dishwasher, with its program, time left and progress, or oven, with its temperature and what it's set to
  - Today's energy and its cost, at the price set on the *Energy* dashboard, and what the last cycle came to
  - Without them, Dreame vacuums use the [Dreame Vacuum Map Card](https://github.com/noambergauz/dreame-vacuum-map-card), and other vacuums [Vacuum Card](https://github.com/denysdovhan/vacuum-card), as before
- Every appliance's dashboard tab is laid out alike: the main card at the top, with the maintenance list beside it where there is one and *Activity*, then the appliance's entities. A robot vacuum's map is no longer shown, other than by the Dreame card (#135)
## 🐛 Fixes
- A browser now always loads the latest dashboard after an upgrade, rather than a cached one, even between betas of the same version
- The *Capabilities* section of an appliance's settings is in plain sentences, since Home Assistant showed its formatting as asterisks and dashes on one line (#128)
## 📚 Documentation
- A [Capabilities and Quirks](https://appliance-autonotify.rhizomatics.org.uk/usage/capabilities_and_quirks/) page records what's been found about how each integration's appliances really behave, for robot vacuums (Roborock, Ecovacs, Roomba+, Narwal) and kitchen appliances, washers and dryers (Home Connect, Home Connect Local, LG ThinQ, Miele, SmartThings). Intended as a resource for anyone automating these appliances or building cards for them, and contributions are welcome
- New FAQs on Live Activities and on changing the end notification's summary

# 1.5.1
## ✨ Enhancements
- A robot vacuum's *problem* binary sensor whose key says it's an error, as the Narwal's *Error*, is a sensor of faults: on for 5 minutes, it's told of by its name, such as "Scruffy: Error", and cleared once it's off (#123)
  - Not one for maintenance due, as the Narwal's *Maintenance required*, nor of the dock's own state, as Roborock's *Water shortage*
- An appliance's settings are tidier: what's known of it, its support and capabilities, is in a collapsed *Capabilities* section rather than at the top, and the note about Supernotify only shows when Supernotify isn't set up
## 🐛 Fixes
- A Roborock without *Cleaning* or sensors of faults, as a roborock.vacuum.ss07, is *Supported* again rather than *Known with gaps*, and no longer has a repair asking how its cleaning went. Only a Roborock without its own *Cleaning progress*, as a Q7, is *Known with gaps*
  - The repair is removed once the fixed version starts

# 1.5.0
## ✨ Enhancements
### Capabilities and quirks (#116)
- A robot vacuum's support level is worked out from what it has, rather than only its integration: a Roborock without *Cleaning*, its own progress or sensors of faults, as a Q7 or Q10, is now *Known with gaps*, so its first cycles are kept for its diagnostics and a repair asks how the first one went
- A Roborock Q7's status is shown as what it's doing, as other Roborocks' is
- The quirks of a vacuum's integration that are allowed for can be switched off, in a collapsed *Quirks* section of its settings: docked for a moment as it sets off, progress held at 100 from the cleaning before, and past errors reported again
  - Switching off *Past errors reported again* has a vacuum stuck in error told of after 30 seconds rather than 10 minutes
- Diagnostics list a vacuum's capabilities and quirks
- See [Capabilities and Quirks](https://appliance-autonotify.rhizomatics.org.uk/usage/capabilities_and_quirks/)
## 🐛 Fixes
- A Live Activity opened before an upgrade that brought Supernotify's live actions, as from 1.2.0, is now cleared once the live actions have it, rather than left on phones beside theirs and after the end (#107)
  - The same for any cycle whose Live Activity was opened one way and carried on the other, as when the *Live Activity through Supernotify's live actions* setting is changed part way through
- Diagnostics give the integration of an appliance through one not known here, and how well it's supported, rather than no integration and *Supported*
## 🔧 Diagnostics
- The debug log says when a cycle is carried on from before a restart, and when a cycle is over
## 🔧 Changes
- Roomba+ is now known here, *Known with gaps* rather than *Best effort* until it's been seen to work with a real Roomba, with its first cycles still kept for its diagnostics. Its vacuums are still set up by themselves. Once it has been seen to work, a Roomba without its *Mission – Progress* and *Mission – Estimated end*, as a 980, stays *Known with gaps*

# 1.4.2
## ✨ Enhancements
- An iRobot Roomba through [Roomba+](https://github.com/johnnyh1975/ha_roomba_plus) has its mission's progress on the bar of its Live Activity, and a countdown to its estimated end, where it reports them, as a Roomba i7 does (#114)
  - Its status is shown as what it's doing, and *Docking mid-mission* and *Charging mid-mission* keep its cleaning going while it recharges to carry on, whatever *Goes back part way through* says
  - The *Live Activity timer* setting is offered for a robot vacuum that says when it will be done
  - See [Robot Vacuums](https://appliance-autonotify.rhizomatics.org.uk/usage/robot_vacuums/)
## 🐛 Fixes
- A robot vacuum with a progress sensor of its own now has only that end its cleaning on reaching 100%, not another percentage of its, such as Roomba+'s *Map learning*, climbing to 100 while it cleans

# 1.4.1
## 🐛 Fixes
- *Goes back part way through* is no longer on to begin with for a robot vacuum only because its dock empties its dustbin, as a Roborock's *Dust collection* switch or *Empty dustbin* button said, since that's done once the cleaning is over. Only a mop or a water tank turns it on
  - A vacuum with it on only for that waited 30 minutes on its dock, rather than the *Wait on the dock*, before its cleaning was over. Its default now follows what it has, unless it was changed in its settings
- *Live Activity progress steps* is now offered for a robot vacuum that reports its progress, as Roborock's do
- The *Appliance maintenance* to-do list has a device of its own, a service, so the *Automatic discovery* entry no longer looks as if it had found an appliance called *Appliance maintenance*
## ✨ Enhancements
- The top of each appliance's settings says what's known of it: its make and model, how well it's supported, and what it goes by and does without, such as a robot vacuum taken not to go back to its dock part way through, or one with no sensors of faults
  - See [Settings](https://appliance-autonotify.rhizomatics.org.uk/configuration/settings/)

# 1.4.0
## ✨ Enhancements
### Fewer pushes on long cycles
- An appliance that keeps changing its finish time no longer sends a Live Activity update for each change, which on a multi-hour washer cycle could use up a phone's daily push limit
  - A move of the finish has to be more than 2 minutes or a twentieth of the time left, and a small move waits up to 15 minutes after the last update. A large move near the end, as a dryer putting its finish back, is still sent at once
  - A washer changing its estimate every minute for many hours now sends about 45 updates rather than about 390
- *Live Activity progress steps* setting, to update the progress bar every 2%, 5%, 10% or 20%, 5% by default
  - See [Live Activity Options](https://appliance-autonotify.rhizomatics.org.uk/configuration/settings/#live-activity-options)
### Robot vacuums back on their dock
- *Goes back part way through* setting for each vacuum, in its *End message* settings. Without it, a vacuum back on its dock straight from cleaning is the end after the *Wait on the dock*, rather than given 30 minutes to set off again
  - On to begin with for a vacuum that looks as if it might go back, with a dock of its own or a mop, water tank or bin, and off otherwise
  - See [Robot Vacuums](https://appliance-autonotify.rhizomatics.org.uk/usage/robot_vacuums/#cycles-and-phases)
- A Roborock going back to wash its mop, by its own status, is no longer taken to be finished
### Support levels
- Each appliance's device has a *Support* sensor: *Supported*, *Known with gaps* or *Best effort*
  - See [Support](https://appliance-autonotify.rhizomatics.org.uk/usage/how_it_works/#support)
- An appliance through an integration not known here, such as a robot vacuum of a make other than Ecovacs or Roborock, has its first cycles kept for its diagnostics, and a repair asks how the first one went
## 🐛 Fixes
- A Live Activity left open by a cycle kept from before Home Assistant restarted, too old to carry on with, is now closed once Home Assistant has started (#107)

# 1.3.1
## ✨ Enhancements
### Appliance Dashboard
- Key entities picked out as badges at the top of each tab of what the appliance is doing
  - For a robot vacuum: main entity, status, battery, cleaning mode, cleaning time, area cleaned, progress and the current room
  - For other appliances similar: main entity state, stage, program, time taken, progress and ETA
  - For power monitors its plug, power and energy
- A robot vacuum tab will automatically include a [Vacuum Card](https://github.com/denysdovhan/vacuum-card) if installed from the Marketplace
- Entities are grouped in same way as on the Device page, into *Controls*, *Sensors*, *Configuration* and *Diagnostic*
- *Activity* widget included, to see what' happened in the past day

# 1.3.0
## ✨ Enhancements
### Live Activity through Supernotify's Live Actions
- Supernotify v2.21.0 introduced enhanced Live Activity support with new actions and managing the lifecycle. Appliance Autonotify now takes full advantage of that.
  - Supernotify looks after opening, updating and closing the Live Activity, manages mobile app discovery, supports snoozing and can leave out idle devices
  - The frequent %age updates no longer clutter up the Supernotify archive
  - Updates without their own messages don't duplicate the percentage now
  - With *Notify end* on, the Live Activity closes as the end notification arrives, rather than staying beside it for 30 seconds. If *Notify end* is off, the live activity will linger for 30 seconds with the closing message
  - There's a fall back switch in case it seems not to work as well
    - See [Settings](https://appliance-autonotify.rhizomatics.org.uk/configuration/settings/#advanced)
### Appliance Dashboard
- A dashboard with a tab for each appliance can be automatically built and kepy up to date
  - Add from *Community dashboards* in **Settings → Dashboards**
    - From Home Assistant 2026.12, see [Dashboard to Open](https://appliance-autonotify.rhizomatics.org.uk/configuration/settings/#dashboard-to-open)
  - Each tab has the appliance's own sensors, settings and diagnostics, its maintenance list, and for admins, links to its device and its settings
  - Built afresh each time it opens, so an appliance added gets its tab at once, and nothing is ever written to it.
  - Alternatively, use *Take control* to make it your own, which won't get overwritten by Appliance AutoNotify
- *Dashboard to open* lists each dashboard's tabs below it, so several appliances can share a dashboard with each tap going to the right tab
  - Only tabs with a URL of their own, the others being opened by their position
  - Worked out as each notification is sent, a tab that's gone falling back to its dashboard
- If there's no *Dashboard to open* set, it will automatically look for a dashboard with the appliance name, or as a tab
- Settings page has a quick link to **Settings → Dashboards**
## 📝 Other changes
- 'Platinum' level reached on the Home Assistant integration quality scale

# 1.2.0
## ✨ Enhancements
### Robot Vacuum Fault Reporting
- Notify faults from a robot vacuum or its dock, for example full dustbin, once it has lasted 5 minutes, and cleared once it's put right (#75)
  - Where its integration has a sensor for it, as Roborock's *Vacuum error* and *Dock error*, which Home Assistant doesn't have yet for the Roborock Q10 ([feature request](https://github.com/orgs/home-assistant/discussions/5756))
  - *Needs help*, if vacuum stuck, and says what's wrong
  - On unless *Notify faults* is switched off in its settings
## 🐛 Fixes
- Robot vacuum reported as offline, with *Notify offline after* chosen, could be reported again after Home Assistant restarted twice
- Live Activity left at 0% for the first minutes of a long cycle, ten of them for a robot vacuum, its first update being at 5%
  - Now updated at every 1% up to 5%, and every 5% after that as before
- Live Activity could still be left open at the end, stuck at 0%, where an iPhone took longer than 30 seconds to tell Home Assistant how to reach it, an open [issue](https://github.com/home-assistant/iOS/issues/5972) of the Companion App
  - Nothing more is sent quietly for 3 minutes after the start, rather than 30 seconds

# 1.1.1
## 🐛 Fixes
- Live Activity could be left open at the end, stuck where it started, as a robot vacuum's at 0%, when several updates came in the first moments of a cycle, each sent as another start before the phone had told Home Assistant how to reach the first
  - Nothing more is sent for 30 seconds after the start, and then only the latest
  - An update waits a few seconds, so what an appliance passes through in moments, as a vacuum transitioning between rooms, isn't sent, nor an update that would change nothing

# 1.1.0
## ✨ Enhancements
- Notifications in the language of Home Assistant, with their usual wording, progress and pre-heating, as their buttons and maintenance messages already were, which was meant for 1.0.0 but left out of it
  - In Italian too, so an Italian Home Assistant now says "Lavatrice: ciclo terminato" where it said "Lavatrice is finished", unless the message was changed in the settings
- Live Activity shows any of the program, the phase and the state, ticked in the settings, all by default, each where the appliance reports it and has something to say
  - The phase is the part of the cycle it's in, such as *Main wash*, *Drying* or an oven *Pre-heating*
  - The state is shown when it's more than running, such as *Paused*, or a robot vacuum *Returning* to its dock, which is now said whether or not the vacuum has a status of its own
  - With the timer, they go in the title beside the name as much as fits, leaving out the program first, then the phase
  - Brought up to date as the appliance pauses and carries on
  - *Live Activity timer* switch in place of choosing the time left in *Live Activity shows*
- *Live Activity title* choice gone, taken over by what's ticked, with choices made before carried over
- **Home Connect Local**
 - Dishwashers supported, now seen through a whole cycle, so no longer offered as new (#28)
   - Their program phase, such as *Main wash* or *Drying*, shown as the phase
   - Its washers, dryers and other appliances still new, till one of each has been tried
- How long a cycle ran, the energy it used and what it cost can be put in the end message, as `{duration}`, `{energy}` and `{cost}`, and when it started as `{start_time}` in the start and end messages (#35, thanks @lollox80)
  - Energy from the appliance's or its smart plug's own energy meter, and cost at the grid price set on the Energy dashboard
  - Each left out where it isn't known, along with a line left with nothing but its emoji
  - Duration and cost written as in the language of Home Assistant, such as *1 Std. 40 Min.* in German, and *$0.45* or *0,45 €*
- An appliance can be told of as offline once its integration can't reach it for longer than chosen, in *Notify offline after*, and as back when it can again
  - None unless chosen, since an appliance switched off at the wall is offline too
  - For one whose network connection has dropped, such as a dishwasher no longer on Wi-Fi, which otherwise goes quiet without a word
## 📚 Documentation
- *What a Cycle Came To* in README, with an example end message, and *Cycle Totals* in How it Works, on how each is worked out

# 1.0.1
## 🐛 Fixes
- Robot vacuum Live Activity no longer left at an old progress, such as 51%, all the way home, where its progress went unavailable with its cloud connection and came back at 100, as Roborock's can as it heads back
  - Shown as it comes back, 100 or short of it where the vacuum couldn't get everywhere
  - A 100 that comes back that way ends the cleaning soon after it's docked, as any other 100 does, rather than 10 minutes later

# 1.0.0
## ✨ Enhancements
- Diagnostics of *Automatic discovery* list the devices that look like appliances but weren't found to be one, with their make, model, integration and their entities' keys, options and states, to attach to an issue asking for their integration to be supported
  - No names, areas or entity ids, since it's meant to be shared
- Raise a repair when there's nowhere to send notifications, with no Supernotify, no targets chosen and no phone with the app, which was only logged
- Error messages now translated
- Translations extended to Chinese (Simplified), Dutch, French, German, Hindi, Polish and Spanish, as well as English and Italian
  - Settings, repairs, error messages, and the buttons and maintenance messages of notifications
  - A smart plug named for an appliance in the language of Home Assistant, such as *Waschmaschine* or *洗衣机*, is found same way as an English named one
## 🐛 Fixes
- Clean up after removed appliances
  - An appliance removed from Home Assistant, as when it's removed from its own integration, no longer left retrying setup for good, now raises a repair offering to remove it here too, with its device
  - Repair goes away again by itself if the appliance is added back
  - Its device can also be deleted by hand once the appliance is gone
## 📝 Other changes
- 'Gold' level reached on the Home Assistant integration quality scale
## 📚 Documentation
- *Appliance Not Found?* in README, on what to send when an appliance isn't discovered
- *Troubleshooting* in README, for an appliance stuck on *Retrying setup*, and for each warning logged when nothing is sent

# 0.14.3
## ✨ Enhancements
- **LG ThinQ** dryers supported, having been seen through whole cycles on 0.14.2 (#27), so set up automatically like any other, with nothing kept of their cycles nor any repair asking how it went
  - Dishwashers still new, offered as *Discovered*, till one has been tried

# 0.14.2
## 🐛 Fixes
- Live Activity countdown and progress kept up to date when an appliance puts its finish back, as an **LG ThinQ** dryer does when the load is still damp (#27)
  - The countdown no longer stops at 0:00 while the cycle carries on
  - Progress measured against the longer cycle, rather than stopping short of the end, for any integration where it's worked out from the time
  - Any integration reporting a finish time or time remaining, with or without progress

# 0.14.1
## ✨ Enhancements
- **LG ThinQ** washers supported, having been seen through a whole cycle (#27), so set up automatically like any other, with nothing kept of their cycles nor any repair asking how it went
  - Dryers and dishwashers still new, offered as *Discovered*, till one of each has been tried
  - A new integration can be supported for some types of appliance before others

# 0.14.0
## ✨ Enhancements
- Maintenance reminders for appliances, optional, cycle based for cleaning and parts replacement
- **Home Connect Local** appliances discovered, as a new integration (#28)
  - Preferred to Home Connect where an appliance is on both, as it's on the local network
  - A countdown from the time remaining, for any integration that reports a duration rather than a finish time
  - A program reported as a sensor rather than a select, for any integration
- **LG ThinQ** washers, dryers and dishwashers discovered, as a new integration (#27)
  - Its one state taken for both the cycle and what it's doing within it
  - Progress worked out from the time the cycle takes and the time left, for any integration that reports those but no progress
  - The type of appliance from the device's model, for any integration that names its models for the type
- **Miele** washers, dryers, dishwashers and ovens discovered, as a new integration
  - Only appliances with a program phase, since fridges, hoods and hobs have the same status
  - Progress worked out from the time taken and the time left, for any integration that reports those
  - *Anti-crease* ends the cycle, as *Wrinkle prevent* does
  - Robot vacuums show their program phase, such as *Returning*, as their status
## 📝 Other changes
- Diagnostics download for each appliance, with its entities as its integration has them
- Groundwork for more integrations:
 - An appliance of an integration whose support is new is offered rather than set up automatically, its first cycles are recorded for its diagnostics, and once one has finished a repair asks how it went
## 📚 Documentation
- New *How it Works* section with the more technical detail from README

# 0.13.0
## ✨ Enhancements
- A cycle under way survives a Home Assistant restart
  -  Carries on from where it was, unless Home Assistant has been off for more than a day
- Live Activity can now also be appliance status where provided, or combined status/programme, e.g. "Vac and Mop · Repositioning"
- Robot Vacuums
  - Use progress percentage where available to show live progress
  - Use the `cleaning_mode` where available as the program
  - Use the `status` where available as the status, such as *Sweeping* or *Relocating*
  - *Live Activity title* and *Live Activity shows* offered for vacuums, *Appliance name only* and *Program and status* by default
- *Live Activity shows* as *Program* now shows the program even where the appliance also reports a status
- With no timer, *Appliance name and program* puts the program in the title where the message doesn't already say it

# 0.12.0
## ✨ Enhancements
- Robot Vacuums
 - Finished 30 seconds after docking, rather than 10 minutes, where the vacuum reports its own progress reaching 100%, as Roborock does
 - Kept as one cleaning through a recharge part way through, and finished 30 seconds after docking, where the vacuum has a sensor for whether it's cleaning, as Roborock's *Cleaning* is
 - *Wait on the dock* setting, under *End message*, for how long a vacuum must stay docked before its cleaning is over otherwise, 10 minutes by default

# 0.11.0
## ✨ Enhancements
- Device Usage
 - Each appliance has a device of its own, listed under it on the integration's page with its model and area
 - Shown as a **Linked device** of the appliance's device from Home Connect, SmartThings, LocalThings or the vacuum's integration, each with that integration's icon, as the same hardware is between integrations such as UniFi and ONVIF.
 - A power monitored appliance's device is instead *connected via* the smart plug, which is other hardware


# 0.10.0
## ✨ Enhancements
- **Robot Vacuums** supported, for any manufacturer with a Home Assistant [Vacuum Integration](https://www.home-assistant.io/integrations/vacuum/). Tested with Ecovacs and Roborock.
- Support **Samsung** washers, dryers and dishwashers, through **SmartThings** or **LocalThings**
 - SmartThings and LocalThings each make a device for the same appliance, both carrying Samsung's id in their identifiers. Devices with an identifier value in common, both with a cycle, are one appliance with the local version picked over the cloud one where available

- *Live Activity title* choice in the settings of each appliance, in place of the *Program in title* switch: *Appliance name and program*, the default, *Program only* or *Appliance name only*. An appliance with *Program in title* switched off is now *Appliance name only*
- *Dashboard to open* set when an appliance is added, to a dashboard named for the appliance, such as "Dishwasher", or for its type, such as "Washing Machine" for a washer. Appliances already set up are left as they are
- *Live Activity shows* choice of *Time remaining*, the default, or *Program* in its place, for appliances whose program says more than the time left, such as one that reports each phase of the cycle as a program of its own

# 0.9.0
## ✨ Enhancements
- Power monitors automatically detected and icons assigned for common usage, for example if its a 'Washing Machine Plug'
## 📝 Other changes
- With a dashboard chosen, where a tap on a notification goes is now sent as a Supernotify [notification level action](https://supernotify.rhizomatics.org.uk/latest/usage/mobile_actions#notification-level-actions)
  - Supernotify sends as `url` to iOS and `clickAction` to Android.
  - Supernotify can also use this tap-thru URL for other notifications that support it, including *HTML5 Push*, *gotify* and *ntfy*
  - Needs Supernotify 2.14.0 or later. Earlier versions will
  ignore the URL, but everything else work
- Supernotify `2.14.0` is the recommended minimum version.
  - Recent versions also have changes not to log when AutoNotify sends scenarios that haven't been configured.


# 0.8.3
## 🐛 Fixes
- Cross compatibility with `voluptuous` and `probatio` to be
able to support Home Assistant from 2026.4 to 2026.10
- Automated build now covers the full range of HA versions

# 0.8.2
## 🐛 Fixes
- Consistent naming as `appliance_autonotify`. No functional change.

# 0.8.1
## ✨ Enhancements
- Original Home Assistant [context](https://data.home-assistant.io/docs/context/) now propagated onto all downstream notification calls, so can be traced easily for example in State history

# 0.8.0
## ✨ Enhancements
- The progress bar of the Live Activity is updated every 5%, rather than every 10%. Notifications of progress, where *Notify progress* is on, are still every 10%
- *Notify start* is now off unless switched on, so the start only opens the Live Activity, silently and on phones. An appliance whose switch has never been changed follows the new default, so switch it on to keep the start notification, which is otherwise no longer sent at all without Supernotify
- *Program in title* switch in the settings of each appliance, with Supernotify, on unless changed. The program is shown beside the name on a Live Activity with a time left, such as "Dishwasher · Intensive 70ºC", since the iOS Lock Screen shows the timer in place of the message, which is where the program was. Switch it off for program names too long to fit
- `{program}` template variable available in *Advanced* to customize the title or message of the start and the end is replaced by the program, as Home Assistant shows it in state view
## 🐛 Fixes
- The Live Activity is no longer left with no progress bar and no program name until the next step of progress. The first progress came within moments of the start, and could reach a phone ahead of it, so is now held back for 5 seconds

# 0.7.1
## ✨ Enhancements
- Action buttons now at the end of a cycle, to mark it as finished (you've emptied the dishwasher, taken out the pie), remind later, or for switchable power monitors only, switch off the plug
- The buttons are now *Finished*, *Remind Later* and *Switch Off*
- *Reminder repeats* setting for how many times the end is sent again, 3 unless changed
- *Switch Off button* setting for a power monitored appliance, to leave the button off the end notification for a smart plug that should stay on. The button is also left off where the smart plug chosen no longer exists
  - Actions can be tuned in the integration settings page
  - Supernotify is required for actions (`notify.send_message` maxes out at a message field)

# 0.7.0
## ✨ Enhancements
- Power monitored appliances can now have a minimum time to run, as well as wattage, to trigger start of a cycle
- Action buttons now to acknowledge end of a cycle or ask for reminder later, e.g. to empty the washing machine
## 🐛 Fixes
- An appliance that is `ready` for a moment and then running again, as an oven is when it starts or has its settings changed, is the same cycle rather than one finished and another started. One left `ready` is finished after 10 seconds
- The start and end notifications are no longer dropped by Supernotify as repeats when a cycle follows soon after another, which left the second cycle with no Live Activity
- An oven switched off before it's up to heat is no longer told of as pre-heated, Home Connect reporting pre-heating finished as it goes off

# 0.6.1
## 📝 Other changes
Package naming consistency and auto build

# 0.6.0
## ✨ Enhancements
- *Notify start* and *Notify end* switches in the settings of each appliance, both on by default. With either off, the Live Activity is still opened and closed, silently and on phones only
- *Notify phases* switch in the settings of an oven, on by default, for the notification that it's up to heat
- The icon follows the type of Home Connect appliance, whatever it has been named, and is on the end notification as well as the Live Activity
- The program an appliance is set to is used where it reports none under way, as an oven does
- An oven warming up, on any program, has a progress bar of its temperature against the one it's set to, with "Pre-heating" or "Fast pre-heat" and both temperatures as the message. Once up to heat "Oven is pre-heated" is sent as a notification of its own, the Live Activity goes on to the program and temperature, such as "Pizza setting, 200°C", and it isn't taken to be warming up again until it has been off

# 0.5.0
## 📝 Other changes
Preparation for HACS release

# 0.4.0
## ✨ Enhancements
- Progress bar updated every 2% for the last 10% of the cycle
- Live Activity updates have the program under way as their message, where the appliance reports one
- *Dashboard to open* in the settings of each appliance, chosen from the dashboards in Home Assistant, for a tap on a notification or the Live Activity
## 📝 Other changes
- Add icons

# 0.3.1
## ✨ Enhancements
- *Notify progress* switch in the settings of each appliance, above the sections and off by default, to be sent a notification every 10% of the cycle. The Live Activity is silently updated either way

# 0.3.0
## ✨ Enhancements
- Simpler install: one screen with a switch for automatic discovery, on by default, which sets up every appliance found now and later with no settings to fill in
- *Automatic discovery* is listed on the integration's page with the appliances, where the switch can be changed
- With automatic discovery off, a discovered appliance is added with a single confirmation
- A power monitored appliance is added with one form, from *Add service*
- Settings are in three closed sections: start message, end message and notification targets
- Titles and messages are shown as they'll be sent, "Dishwasher started", with no `{name}` template
- Without Supernotify, targets are optional, defaulting to every phone with the Home Assistant app

# 0.2.2
## ✨ Enhancements
- Progress bar updated as soon after creation as possible, when the appliance first reports it
