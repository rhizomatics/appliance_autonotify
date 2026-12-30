<!-- hq:begin -->
<!-- Generated in rhizomatics/hq (lines/homeassistant/agents.md) and copied in by sync-admin: change it there, never here. -->

This repo is a Rhizomatics product on the [Home Assistant line](https://hq.rhizomatics.org.uk/lines/homeassistant/), run
from [Rhizomatics HQ](https://hq.rhizomatics.org.uk/). HQ's policies are the rules here, and this file adds only what is
particular to the repo. Read the policies a task touches before starting it:

- [Development](https://hq.rhizomatics.org.uk/policies/development/): How a change to a product is made and checked:
  recorded decisions first, tests, a running instance, the standard commands.
- [Design](https://hq.rhizomatics.org.uk/policies/design/): RFCs, design principles and roadmaps in each product repo's
  `docs/`, where decisions are written down, and pull requests checked against them.
- [Agent instructions](https://hq.rhizomatics.org.uk/policies/agent_instructions/): One AGENTS.md at each repo's root:
  HQ's block, then only what is particular to the repo. No CLAUDE.md, symlinks or copied agents.
- [Home Assistant Alignment](https://hq.rhizomatics.org.uk/policies/hass-alignment/): Home Assistant components as
  exemplary citizens: Quality Scale, UI configuration, new features within the month.
- See also the [Home Assistant strategy](https://hq.rhizomatics.org.uk/strategies/homeassistant/) for where the line is
  heading, and [every policy](https://hq.rhizomatics.org.uk/policies/).

Standard commands ([Development](https://hq.rhizomatics.org.uk/policies/development/#standard-commands)); below, this
file lists any that differ:

- Install, as CI does: `uv sync --all-extras --dev`
- Run the tests: `uv run pytest`
- Lint and fix: `uv run ruff check --fix`
- Format: `uv run ruff format`
- Type check: `uv run mypy <package>`, `uv run ty check`
- Spell check: `uv run codespell`
- Every pre-commit hook on staged files: `prek run`
- Build the docs without a server: `uv run --group docs properdocs build`
- Check each integration module's coverage, after the tests (Home Assistant components): `mise run coverage-modules`
- Refresh dependencies and tools: `mise run refresh`

<!-- hq:end -->

## Appliance AutoNotify

A Home Assistant integration that notifies when household appliances start and finish their cycles, with Live
Activities on iPhones, and needs no automations or YAML.

### What integrations really report

`docs/usage/capabilities_and_quirks.md` records what each integration really reports, under *By integration*: entity
names and translation keys, states, and behaviour, each marked **Seen** on a real appliance or **Source** from the
integration's code, with the issue it came from. It's written for people and agents outside this project too, so keep
it in plain Home Assistant terms.

- Read it before changing how an integration's appliances are found, judged or ended, such as a vacuum profile.
- Record what's learned about an integration there, from an issue, a user's history or diagnostics, or a running
  instance, even when no code changes, as for the Narwal in #107.
- The comments on the constants in `const.py` say the same for the code. Keep the two in step.
- A profile's `expects` never asks for more than the appliance it was seen to work on reports. In 1.5.0 the
  Roborock profile expected a *Cleaning* sensor and fault sensors that the reference vacuum doesn't have, so the
  vacuum it was tested on was *Known with gaps* and got a repair (#122). Check the reference appliance before
  changing how its kind is judged.

### Dashboard cards

Before proposing a main card for the dashboard, read the main card decisions in
`docs/developer/rfcs/rfc0001_appliance_dashboards.md`, under *Decisions*: what a card must be, and the cards already
turned down. If unsure whether a card fits, say so and ask: the maintainer tries cards themselves.

### Running instance

Set-up for `ha-repl` against a development Home Assistant: `docs/developer/ha_repl.md`.
