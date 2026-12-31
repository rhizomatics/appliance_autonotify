---
tags:
  - developer
  - debugging
  - ha-repl
  - repl
icon: lucide/terminal
description: Using the ha-repl developer shell to inspect a running Appliance Autonotify
---
# Developer Shell

[Home Assistant REPL](https://homeassistant-repl.rhizomatics.org.uk) (`ha-repl`) runs Python against a running Home Assistant, either at an interactive prompt or one snippet at a time.

It is for checking how Appliance Autonotify really behaves on a running instance, where the alternative is reading the source and guessing, or adding log lines and restarting.

!!! warning
    In live and exec modes, whatever is typed runs inside Home Assistant, with everything that the `hass` object can reach. Use a development instance or devcontainer unless you are sure of what a statement does.


## Set Up

1. In this repository `homeassistant-repl` is one of the development dependencies, so after `uv sync` it runs as `uv run ha-repl`. Elsewhere, install it with `uv tool install homeassistant-repl`, or run it without installing as `uvx --from homeassistant-repl ha-repl`. It needs Python 3.14.
2. Set `HASS_SERVER` and `HASS_TOKEN`, in the environment or a `.env` file in the repository root, or name a server in `~/.config/ha-repl/config.toml`. `ha-repl servers` lists what is configured.
3. For live and exec modes, install the `ha_repl_server` custom component on the Home Assistant instance, at the same version as the `ha-repl` client. API mode works without it.

If you have no development Home Assistant, `ha-repl` can start a throwaway one on your own machine, with demo devices and this checkout's Appliance Autonotify in it:

```bash
ha-repl scratch start --component custom_components/appliance_autonotify
ha-repl --server scratch live
```

Appliance Autonotify still has to be added to it, from the address and login that `ha-repl scratch status` gives. `ha-repl scratch restart` picks up changed code, and it deletes itself after 4 hours. See [Scratch Home Assistant](https://homeassistant-repl.rhizomatics.org.uk/usage/scratch/).


## Using It

### Interactive

```bash
ha-repl live
```

```python
>>> ce=hass.config_entries.async_entries("appliance_autonotify")[0]
>>> show(ce)
>>> list(obj.find_paths(platform='appliance_autonotify')) # also works on API mode
```

`help(thing)` prints a short summary of an object's methods and properties, which is a quick way round an unfamiliar class.

### One Snippet

`exec` runs a snippet and exits, which suits scripts, and is what an AI coding agent uses:

```bash
ha-repl --json exec -t 30 - <<'PY'
[ e for e in ent_reg.entities.values() if e.platform=='home_connect']
PY
```

Objects stay inside Home Assistant and only plain data comes back - strings, numbers, lists and dicts - so shape the last expression that way. Anything else is returned as its `repr()`.

### With a Coding Agent

The `ha-repl` skill teaches a coding agent to use `exec` mode. [Agent Skill](https://homeassistant-repl.rhizomatics.org.uk/usage/modes/exec_mode/#agent-skill) in the `ha-repl` documentation says how to install it in Claude Code, OpenCode, OpenChamber, pi and others.
