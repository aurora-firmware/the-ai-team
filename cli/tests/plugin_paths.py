"""Location of the plugin files, for tests.

Tests read the plugin only through these paths, so a change to the plugin
layout is made here and nowhere else.
"""

from __future__ import annotations

from pathlib import Path

PLUGIN_ROOT = Path(__file__).parents[2] / "plugin"
SETUP_ASSETS = PLUGIN_ROOT / "skills" / "setup" / "assets"
