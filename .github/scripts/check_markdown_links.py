#!/usr/bin/env python3
"""Check repository-relative links in Markdown files.

External URLs are intentionally skipped so CI does not fail because a third-party
website is temporarily unavailable. This check validates local file targets.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
LINK_RE = re.compile(r"!?(?:\[[^\]]*\])\(\s*(?:<([^>]+)>|([^\s)]+))")
REFERENCE_RE = re.compile(r"^\s*\[[^\]]+\]:\s*(?:<([^>]+)>|([^\s]+))", re.MULTILINE)


def markdown_files() -> list[Path]:
    return sorted(
        path for path in ROOT.rglob("*.md")
        if ".git" not in path.parts and ".venv" not in path.parts
    )


def check_file(markdown: Path) -> list[str]:
    content = markdown.read_text(encoding="utf-8")
    targets = []
    targets.extend(match.group(1) or match.group(2) for match in LINK_RE.finditer(content))
    targets.extend(match.group(1) or match.group(2) for match in REFERENCE_RE.finditer(content))

    errors = []
    for raw_target in targets:
        target = raw_target.strip().strip("'\"")
        if not target or target.startswith("#"):
            continue

        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc:
            continue

        path_text = unquote(parsed.path)
        if not path_text:
            continue

        candidate = (ROOT / path_text.lstrip("/")) if path_text.startswith("/") else (markdown.parent / path_text)
        candidate = candidate.resolve()
        try:
            candidate.relative_to(ROOT)
        except ValueError:
            errors.append(f"{markdown.relative_to(ROOT)}: link escapes repository: {raw_target}")
            continue

        if not candidate.exists():
            errors.append(f"{markdown.relative_to(ROOT)}: missing target: {raw_target}")
    return errors


def main() -> int:
    files = markdown_files()
    errors = [error for path in files for error in check_file(path)]
    if errors:
        print("Markdown local-link check failed:")
        print("\n".join(f"- {error}" for error in errors))
        print(f"\nChecked {len(files)} Markdown files; found {len(errors)} broken links.")
        return 1

    print(f"Markdown local-link check passed: {len(files)} files checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
