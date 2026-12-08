#!/usr/bin/env python3
"""Create or update the workspace for the pr-issue-hunter skill.

Run this once after the onboarding interview has answers, then again whenever the
watchlist or the autonomy level changes.

  python setup.py --mode propose --watchlist owner/repo,owner/repo2
  python setup.py --add-watchlist owner/repo3        # append, keeps the rest
  python setup.py --mode submit                     # change the autonomy level

It writes <root>/.workbuddy/pr-hunter/config.json and creates state/ + reports/.
It never touches a remote repository.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

MODES = {
    "observe": "Only read and report. No local edits, no comments, no PRs.",
    "propose": "Investigate deeply and write a plan/diagnosis for the user. No code changes, no public actions.",
    "branch": "Fix locally on a branch and verify, but never push and never open a PR.",
    "submit": "Open branches, push, comment and open PRs without asking each time. Highest risk.",
}

DEFAULTS = {
    "login": "",
    "mode": "propose",
    "cadence_hours": 3,
    "watchlist": [],
    "blacklist": [],
    "issue_window_days": 45,
    "max_open_prs_per_repo": 1,
    "report_language": "zh",
    "notes_file": "NOTES.md",
}


def workspace_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get("PR_HUNTER_ROOT")
    return Path(env).expanduser().resolve() if env else Path.cwd()


def gh_bin() -> str | None:
    return os.environ.get("GH_BIN") or shutil.which("gh")


def detect_login() -> str:
    gh = gh_bin()
    if not gh:
        return ""
    proc = subprocess.run(
        [gh, "api", "user", "--jq", ".login"], capture_output=True, text=True, encoding="utf-8"
    )
    return (proc.stdout or "").strip() if proc.returncode == 0 else ""


def auth_state() -> str:
    gh = gh_bin()
    if not gh:
        return "gh not found on PATH (install GitHub CLI, or set GH_BIN)"
    proc = subprocess.run([gh, "auth", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    first = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
    return first[0] if first else ("logged in" if proc.returncode == 0 else "not authenticated")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", help="workspace root (default: $PR_HUNTER_ROOT or cwd)")
    parser.add_argument("--login", help="GitHub login to watch; omit to auto-detect")
    parser.add_argument("--mode", choices=sorted(MODES))
    parser.add_argument("--cadence-hours", type=int)
    parser.add_argument("--window-days", type=int)
    parser.add_argument("--watchlist", help="comma-separated owner/repo list (replaces the current one)")
    parser.add_argument("--add-watchlist", help="comma-separated owner/repo list (appended)")
    parser.add_argument("--blacklist", help="comma-separated owner/repo list (replaces the current one)")
    parser.add_argument("--reset", action="store_true", help="discard the existing config and start from defaults")
    args = parser.parse_args()

    root = workspace_root(args.root)
    base = root / ".workbuddy" / "pr-hunter"
    config_path = base / "config.json"
    base.mkdir(parents=True, exist_ok=True)
    (base / "state").mkdir(exist_ok=True)
    (base / "reports").mkdir(exist_ok=True)

    if config_path.exists() and not args.reset:
        # Merge onto what is already there: a one-flag edit must never silently
        # drop the watchlist the user agonised over.
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        print(f"config updated: {config_path}")
    else:
        cfg = dict(DEFAULTS)
        template = Path(__file__).resolve().parents[1] / "assets" / "config.template.json"
        if template.exists():
            cfg.update(json.loads(template.read_text(encoding="utf-8")))
        cfg["login"] = detect_login()
        print(f"config {'reset' if args.reset else 'created'}: {config_path}")

    if args.login:
        cfg["login"] = args.login
    elif not cfg.get("login"):
        cfg["login"] = detect_login()

    if args.mode:
        cfg["mode"] = args.mode
    if args.cadence_hours:
        cfg["cadence_hours"] = args.cadence_hours
    if args.window_days:
        cfg["issue_window_days"] = args.window_days
    if args.watchlist is not None:
        cfg["watchlist"] = [r.strip() for r in args.watchlist.split(",") if r.strip()]
    if args.add_watchlist:
        extra = [r.strip() for r in args.add_watchlist.split(",") if r.strip()]
        cfg["watchlist"] = sorted({*(cfg.get("watchlist") or []), *extra})
    if args.blacklist is not None:
        cfg["blacklist"] = [r.strip() for r in args.blacklist.split(",") if r.strip()]

    overlap = {r.lower() for r in cfg.get("watchlist") or []} & {r.lower() for r in cfg.get("blacklist") or []}
    if overlap:
        print(f"  ! in both lists, blacklist wins: {', '.join(sorted(overlap))}")

    config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"login      : {cfg.get('login') or '(unresolved)'}")
    print(f"mode       : {cfg.get('mode')} -- {MODES.get(cfg.get('mode', ''), '?')}")
    print(f"cadence    : every {cfg.get('cadence_hours')} h")
    print(f"window     : {cfg.get('issue_window_days')} days")
    print(f"watchlist  : {len(cfg.get('watchlist') or [])} repo(s)")
    print(f"blacklist  : {len(cfg.get('blacklist') or [])} repo(s)")
    print(f"gh auth    : {auth_state()}")
    print(f"workspace  : {base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
