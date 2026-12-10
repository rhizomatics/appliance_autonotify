# AGENTS.md

Guidance for coding agents working in this repository. `CLAUDE.md` imports this file.

## Project Context

Appliance AutoNotify is a Home Assistant custom integration, from the Home Assistant Marketplace, that notifies when
household appliances start and finish their cycles, with Live Activities on iPhones, and needs no automations or YAML.

It aims at the highest level of the
[Home Assistant Integration Quality Scale](https://contributors.home-assistant.io/core/quality-scale/), assessed in
`custom_components/appliance_autonotify/quality_scale.yaml`. Dependencies stay consistent with Home Assistant's
production dependencies. Test coverage stays above 90%, with a regression test for each bug fix and tests for each new
feature.

Ruff formats and lints, uv and mise manage dependencies and tools, mypy (strict for the integration) and ty check
types, pytest tests and codespell checks spelling. Documentation uses properdocs with the MaterialX theme, published to
GitHub Pages at appliance-autonotify.rhizomatics.org.uk. Design principles are in
`docs/developer/design_principles.md`, proposals in `docs/developer/rfcs/`.

Notification texts and the config flow are translated in `custom_components/appliance_autonotify/translations/`, with
`en.json` the source. Custom integrations have no `strings.json`. Keep the other languages in step when changing
user-facing text, or say in the PR which ones are left behind.

## Testing

Tests need no running Home Assistant: they use Home Assistant's own `pytest-homeassistant`, through
`tests/ha_testing.py`, which falls back to `pytest-homeassistant-custom-component` for the releases before 2026.11 that
CI still tests.

## Checking against a running Home Assistant

Check how Appliance AutoNotify really behaves on a running instance rather than guessing from source, with `ha-repl`
(the `ha-repl` skill, from the `homeassistant-repl` plugin in the rhizomatics/agent-plugins marketplace; set-up in
`docs/developer/ha_repl.md`). Use a development instance with `ha_repl_server` installed. Use any other instance only
when the user asks, and read-only unless told otherwise.

## Project Commands

- `uv sync` - install
- `uv run pytest` - run tests
- `uv run ruff check --fix` - lint and auto-fix
- `uv run ruff format` - format code
- `uv run mypy custom_components/appliance_autonotify` - type check
- `ty check` - type check with ty
- `uv run codespell` - spell check
- `prek run` - check all staged files
- `uv run --group docs properdocs build` - build the documentation without starting a server
