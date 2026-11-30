"""Validate that every bundled script has a complete metadata entry.

Exits with status 1 (and prints the offending paths) when something is wrong,
so it can be wired into CI or run after adding new scripts.

Usage:
    python tools/validate_metadata.py
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
METADATA_PATH = os.path.join(ROOT, "metadata.json")

REQUIRED_FIELDS = ("title_en", "description_ar", "description_en", "tags", "risk", "restart")
VALID_RISKS = ("Low", "Medium", "High")


def discover_scripts() -> list[str]:
    paths: list[str] = []
    for entry in sorted(os.listdir(DATA_DIR)):
        folder = os.path.join(DATA_DIR, entry)
        if not os.path.isdir(folder) or not entry[:1].isdigit():
            continue
        for filename in os.listdir(folder):
            if filename.lower().endswith(".ps1"):
                paths.append(f"{entry}/{filename}")
    return paths


def main() -> int:
    with open(METADATA_PATH, encoding="utf-8") as handle:
        metadata = json.load(handle)

    scripts = discover_scripts()
    problems: list[str] = []

    missing = sorted(set(scripts) - set(metadata))
    orphaned = sorted(set(metadata) - set(scripts))
    problems.extend(f"missing metadata: {path}" for path in missing)
    problems.extend(f"metadata without script: {path}" for path in orphaned)

    titles: dict[str, str] = {}
    for path in sorted(set(scripts) & set(metadata)):
        entry = metadata[path]
        for field in REQUIRED_FIELDS:
            if field not in entry:
                problems.append(f"{path}: missing field '{field}'")
        if entry.get("risk") not in VALID_RISKS:
            problems.append(f"{path}: invalid risk {entry.get('risk')!r}")
        if not str(entry.get("description_ar", "")).strip():
            problems.append(f"{path}: empty Arabic description")
        if not str(entry.get("description_en", "")).strip():
            problems.append(f"{path}: empty English description")
        if not isinstance(entry.get("tags"), list) or not entry.get("tags"):
            problems.append(f"{path}: tags must be a non-empty list")
        if not isinstance(entry.get("restart"), bool):
            problems.append(f"{path}: restart must be a boolean")
        title = entry.get("title_en", "")
        if title in titles:
            problems.append(f"{path}: duplicate title '{title}' (also {titles[title]})")
        else:
            titles[title] = path

    print(f"scripts on disk : {len(scripts)}")
    print(f"metadata entries: {len(metadata)}")
    print(f"unique titles   : {len(titles)}")

    if problems:
        print(f"\n{len(problems)} problem(s):")
        for problem in problems:
            print(f"  - {problem}")
        return 1

    print("\nAll metadata entries are complete and consistent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
