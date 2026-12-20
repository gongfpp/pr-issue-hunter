#!/usr/bin/env python3
"""Context budget check for the long-running notes the hunter accumulates.

A recurring round keeps appending lessons to a notes file. That file is read
into context on every round, so unchecked growth quietly makes every later round
more expensive and less accurate: the rules that matter end up buried past the
point anyone reads. Weekly distillation alone does not keep up when a round adds
a few KB and distillation happens once a week.

This script only measures and points at the biggest sections. It never edits.

  python budget.py                 # check, exit 1 if any file is over its cap
  python budget.py --sections 15   # show more sections, biggest first

Config (<workspace>/config.json, default workspace ~/.pr-hunter):
  "notes": [
    {"path": "NOTES.md",            "cap_bytes": 12288},
    {"path": "NOTES-appendix.md",   "cap_bytes": null}
  ]
Paths are relative to the hunter workspace. `cap_bytes: null` means unbounded.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path


def workspace_root(explicit: str | None) -> Path:
    """--root > $PR_HUNTER_ROOT > ~/.pr-hunter (never the current directory)."""
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get("PR_HUNTER_ROOT")
    return Path(env).expanduser().resolve() if env else (Path.home() / ".pr-hunter")


def default_notes() -> list[dict]:
    return [
        {"path": "NOTES.md", "cap_bytes": 12288},
        {"path": "NOTES-appendix.md", "cap_bytes": None},
    ]


def sections(text: str) -> list[tuple[str, int]]:
    """(heading, bytes) for each level-2 section, in file order."""
    parts = re.split(r"(?m)^(?=## )", text)
    out: list[tuple[str, int]] = []
    for part in parts:
        if not part.startswith("## "):
            continue
        head = part.splitlines()[0].lstrip("# ").strip()
        out.append((head[:70], len(part.encode("utf-8"))))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", help="workspace directory (default: $PR_HUNTER_ROOT or ~/.pr-hunter)")
    parser.add_argument("--sections", type=int, default=8, help="how many sections to list per file")
    args = parser.parse_args()

    root = workspace_root(args.root)
    base = root
    config_path = base / "config.json"
    notes = default_notes()
    if config_path.exists():
        try:
            notes = json.loads(config_path.read_text(encoding="utf-8")).get("notes") or notes
        except Exception:  # noqa: BLE001 - a bad config must not block the check
            pass

    over = 0
    for entry in notes:
        path = base / str(entry.get("path") or "").lstrip("/")
        cap = entry.get("cap_bytes")
        if not path.exists():
            print(f"MISSING {entry.get('path')} (nothing to measure)")
            continue
        raw = path.read_bytes()
        size = len(raw)
        text = raw.decode("utf-8", errors="replace")
        if cap:
            headroom = int(cap) - size
            state = "OVER" if headroom < 0 else "ok"
            if headroom < 0:
                over += 1
            print(f"{state:4} {entry.get('path')} {size} B / {int(cap)} B (headroom {headroom} B)")
        else:
            print(f"     {entry.get('path')} {size} B (unbounded)")
        top = sorted(sections(text), key=lambda s: s[1], reverse=True)[: max(0, args.sections)]
        for head, nbytes in top:
            print(f"       {nbytes:>6} B  {head}")
        if b"\r\n" in raw:
            print("       ! CRLF line endings detected; normalise to LF before diffing")

    print("BUDGET_OVER" if over else "BUDGET_OK")
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
