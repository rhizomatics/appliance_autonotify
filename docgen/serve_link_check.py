from __future__ import annotations

from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from properdocs.config.defaults import ProperDocsConfig

# The link checker, htmlproofer, checks every external link on every build, and under `serve` that's every save, so
# GitHub and other sites start turning it away as too many requests, and then fail the real build too. It's off for
# `serve`, and still checks everything in `build`. Properdocs loads a hook once a session, so what `on_startup` is
# told lasts through every rebuild, while htmlproofer is made afresh for each, so `on_config` turns it off each time.
LINK_CHECKER = "htmlproofer"

_serving = False


def on_startup(command: Literal["build", "gh-deploy", "serve"], dirty: bool) -> None:
    """Properdocs hook, noting whether the docs are being served"""
    global _serving
    _serving = command == "serve"


def on_config(config: ProperDocsConfig) -> None:
    """Properdocs hook, turning the link checker off while serving"""
    checker = config.plugins.get(LINK_CHECKER)
    if _serving and checker is not None:
        checker.config["enabled"] = False
