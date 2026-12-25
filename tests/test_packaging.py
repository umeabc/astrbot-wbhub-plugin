"""Packaging & README/brief.md split contract.

brief.md lives in the GitHub repository only. It must never be packed into
the release zip, and README.md carries only command usage plus a pointer.
These tests run BOTH in a git checkout (where brief.md exists) and inside
the extracted release zip (where brief.md is intentionally absent).
"""
from __future__ import annotations

import pathlib

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_MOVED_HEADINGS = ("## 安装", "## 配置", "## 安全", "## 实现要点", "## 测试", "## 兼容性")
_MOVED_USAGE_DETAILS = ("### 账号状态词表", "### 网关更新提示", "网关更新提示（")


def test_gitattributes_excludes_brief_md_from_git_archive():
    text = (_ROOT / ".gitattributes").read_text(encoding="utf-8")
    rules = [line.strip() for line in text.splitlines() if line.strip()]
    assert "brief.md export-ignore" in rules


def test_readme_keeps_usage_only_and_links_brief_md():
    readme = (_ROOT / "README.md").read_text(encoding="utf-8")
    assert "## 用法" in readme
    assert "brief.md" in readme
    # GitHub-renderable link (README is also read inside AstrBot from the zip).
    assert "https://github.com/umeabc/astrbot-wbhub-plugin/blob/main/brief.md" in readme
    for heading in _MOVED_HEADINGS + _MOVED_USAGE_DETAILS:
        assert heading not in readme, f"{heading} should live in brief.md, not README.md"
    # Quick-reference README only: no long tables of status strings or sample walls.
    assert len(readme) < 2500
    assert readme.count("\n") < 70


def test_brief_md_holds_moved_content_when_present_in_repo():
    brief_path = _ROOT / "brief.md"
    if not brief_path.exists():
        # Expected inside the packaged plugin zip: brief.md was export-ignored.
        return
    brief = brief_path.read_text(encoding="utf-8")
    for heading in ("## 安装", "## 配置", "## 安全", "## 实现要点", "## 兼容性",
                    "## 详细用法与输出说明", "### 账号状态词表", "网关更新提示（"):
        assert heading in brief, f"{heading} missing from brief.md"
    assert "## 用法" not in brief
    assert "v2.8.7" in brief


def test_readme_version_and_hub_baseline_are_consistent():
    import re

    meta = (_ROOT / "metadata.yaml").read_text(encoding="utf-8")
    version = re.search(r"(?m)^version:\s*(\S+)\s*$", meta).group(1)
    readme = (_ROOT / "README.md").read_text(encoding="utf-8")
    assert f"当前版本：**{version}**" in readme
    assert "上游契约基线：WorkBuddy Hub **v2.8.7**" in readme
