"""The documented browser examples and release references agree with the package."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from apex_ua_rotator import DEFAULT_PROFILE_NAME, UserAgentRotator, __version__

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


def test_documents_describe_the_default_profile():
    rotator = UserAgentRotator.from_bundled_profile()
    name = DEFAULT_PROFILE_NAME
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"{len(rotator)} internally consistent strings" in readme
    assert f"""rotator.metadata["as_of"]            # '{rotator.metadata["as_of"]}'""" in readme
    assert f"The default `{name}`" in readme
    notes = (ROOT / "src" / "apex_ua_rotator" / "profiles" / name).with_suffix(".md").read_text(encoding="utf-8")
    assert f"- {len(rotator)} unique User-Agent strings" in notes
    for banner in ("banner-dark.svg", "banner-light.svg"):
        svg = (ROOT / "docs" / "assets" / banner).read_text(encoding="utf-8")
        assert name.removesuffix(".json") in svg
        shown = re.findall(r">(\d+\.\d\d)%<", svg)
        assert shown == [f"{entry.weight:.2f}" for entry in rotator.entries[:5]]


def test_documented_commands_name_the_current_version():
    for path, count in (("README.md", 10), ("docs/VALIDATION.md", 6), ("tools/build_release.py", 1)):
        text = (ROOT / path).read_text(encoding="utf-8")
        named = re.findall(r"(?:download[ /]v|checkout v|rotator-)(\d+\.\d+\.\d+)", text)
        assert named == [__version__] * count, path
