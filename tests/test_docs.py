"""The documented browser examples and release references agree with the package."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from apex_ua_rotator import UserAgentRotator

ROOT = Path(__file__).resolve().parents[1]
BROWSER_USAGE = (ROOT / "docs" / "BROWSER_USAGE.md").read_text(encoding="utf-8")
SNIPPETS = re.findall(r"```python\n(.*?)```", BROWSER_USAGE, flags=re.DOTALL)
EXAMPLES = {
    "playwright-doc": next(code for code in SNIPPETS if "playwright" in code),
    "selenium-doc": next(code for code in SNIPPETS if "selenium" in code),
    "playwright-example": (ROOT / "examples" / "playwright_context.py").read_text(encoding="utf-8"),
}


@pytest.mark.parametrize("name", EXAMPLES)
def test_chromium_examples_offer_only_desktop_chromium_identities(name, monkeypatch):
    """The examples start a desktop Chromium, so no phone, tablet, Safari or Firefox string may be drawn."""
    for module in ("playwright", "playwright.sync_api", "selenium", "selenium.webdriver"):
        monkeypatch.setitem(sys.modules, module, MagicMock())
    offered: list[str] = []
    select = UserAgentRotator.select

    def recording_select(self, *args, **kwargs):
        offered.extend(entry.user_agent for entry in self.entries)
        return select(self, *args, **kwargs)

    monkeypatch.setattr(UserAgentRotator, "select", recording_select)
    exec(compile(EXAMPLES[name], name, "exec"), {"__name__": "__main__"})

    assert offered
    unsuitable = {ua for ua in offered if "Chrome/" not in ua or re.search("Android|iPhone|iPad|Mobile", ua)}
    assert unsuitable == set()
