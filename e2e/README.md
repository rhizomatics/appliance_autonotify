# End-to-end check

Installs Appliance AutoNotify in the official Home Assistant image, with a pretend phone, smart plug and robot vacuum, and
uses it through the browser: discovery, settings, the dashboard, cycles and their notifications, maintenance, a restart, and
Supernotify.

```bash
e2e/run.sh                 # this checkout
VERSION=1.7.1 e2e/run.sh   # a published release
```

It needs Docker, Node and Google Chrome, and ports 8123 and 8999 free. `HA_VERSION` picks the Home Assistant release, by default
the latest.

It runs on pull requests that change the code, and by hand for a published release from **Actions → End-to-end check**. It
only reports: a failure doesn't block a merge or a release. When behaviour is changed on purpose, change the check in the
same pull request. What it expects comes from the docs, not from what the code happens to do.

**Look at the screenshots**, in `e2e/out` or the run's `e2e-logs`. A script only finds what it was told to look for.
