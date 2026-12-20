#!/usr/bin/env python3
"""Opportunity radar: which watched repos have a fresh issue worth judging?

Why this is separate from the sentinel
--------------------------------------
"Did one of my PRs move" and "did some other repo open a new issue" are
independent events. Gating this scan on the sentinel means the radar never turns
on whenever the user's own PR side is quiet. Two scripts, two questions.

Usage
-----
  python radar.py --save          # diff against last snapshot, then persist
  python radar.py                 # diff only (read-only)
  python radar.py --full --save   # rebuild the baseline
  python radar.py --touched       # also list watched issues that got new replies

Exit codes
----------
  0  nothing new (or only comment churn, which is not a candidate)
  3  new issue(s) in the window
  1  scan failure -> fall back to a manual sweep

Config
------
Reads <workspace>/config.json (default workspace: ~/.pr-hunter, override with
--root or $PR_HUNTER_ROOT). Repos in `blacklist` are dropped BEFORE any request:
the point of pulling a repo is to never touch it again. Repos where our own PR
is still open are skipped too (one open PR per repo is a hard rule, so such an
issue is dead on arrival and costs a wasted judgement). When
`source.watchlist_issues` is false the radar scans nothing and exits 0.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

OCCUPANCY_MAX_AGE_H = 72  # older footprint snapshot => disable the filter
MAX_PRINT_NEW = 60
MAX_PRINT_UPDATED = 25
MAX_PRINT_BASE = 20


def workspace_root(explicit: str | None) -> Path:
    """--root > $PR_HUNTER_ROOT > ~/.pr-hunter (never the current directory)."""
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get("PR_HUNTER_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    return Path.home() / ".pr-hunter"


def gh_binary() -> str:
    override = os.environ.get("GH_BIN")
    if override:
        return override
    found = shutil.which("gh")
    if not found:
        raise RuntimeError("gh CLI not found on PATH (set GH_BIN to its full path)")
    return found


def gh_json(args: list[str]) -> dict:
    proc = subprocess.run(
        [gh_binary(), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {(proc.stderr or '').strip()[:300]}")
    raw = (proc.stdout or "").strip()
    return json.loads(raw) if raw else {}


def load_config(root: Path) -> dict:
    path = root / "config.json"
    if not path.exists():
        raise RuntimeError(f"missing config: {path} (run setup.py first)")
    return json.loads(path.read_text(encoding="utf-8"))


def fetch_repo_issues(repo: str, window_days: int, by_created: bool = True) -> list[dict]:
    since = (datetime.now(timezone.utc) - timedelta(days=window_days)).strftime("%Y-%m-%d")
    # Filter on CREATED by default: the question is "what new bug appeared".
    # Filtering on UPDATED drags in every busy thread, which burns the search
    # rate limit (~30 req/min) and makes the result set jitter at the boundary.
    field = "created" if by_created else "updated"
    rows: list[dict] = []
    for page in range(1, 3):
        payload = gh_json(
            [
                "api", "--method", "GET", "search/issues",
                "-f", f"q=repo:{repo} is:issue is:open {field}:>{since}",
                "-f", "sort=created",
                "-f", "order=desc",
                "-f", "per_page=100",
                "-f", f"page={page}",
            ]
        )
        items = payload.get("items", [])
        for item in items:
            rows.append(
                {
                    "repo": repo,
                    "number": item["number"],
                    "title": (item.get("title") or "").replace("\t", " ")[:88],
                    "created_at": item.get("created_at"),
                    "updated_at": item.get("updated_at"),
                    "comments": item.get("comments"),
                    "labels": [lb["name"] for lb in (item.get("labels") or [])][:3],
                    "url": item.get("html_url"),
                }
            )
        if len(items) < 100:
            break
    return rows


def occupied_repos(footprint: Path) -> tuple[set[str], str]:
    """Repos where one of our PRs is still open. Local read, zero API calls.

    A stale snapshot disables the filter instead of hiding opportunities: a repo
    that freed up in the meantime would otherwise stay invisible.
    """
    if not footprint.exists():
        return set(), "no-snapshot"
    try:
        payload = json.loads(footprint.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return set(), "bad-snapshot"
    gen = payload.get("generated_at") or ""
    try:
        stamp = datetime.strptime(gen, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except Exception:  # noqa: BLE001
        return set(), "no-timestamp"
    age_h = (datetime.now(timezone.utc) - stamp).total_seconds() / 3600
    if age_h > OCCUPANCY_MAX_AGE_H:
        return set(), f"stale {age_h:.0f}h"
    repos = {
        (row.get("repo") or "").lower()
        for row in (payload.get("items") or {}).values()
        if row.get("kind", "pr") == "pr" and row.get("repo")
    }
    return repos, f"snapshot {gen[:16]}"


def load_prev(state: Path) -> dict[str, dict]:
    if not state.exists():
        return {}
    try:
        return json.loads(state.read_text(encoding="utf-8")).get("issues", {})
    except Exception:  # noqa: BLE001
        return {}


def save(state: Path, current: dict[str, dict]) -> None:
    state.parent.mkdir(parents=True, exist_ok=True)
    slim = {k: {"updated_at": r["updated_at"], "comments": r["comments"]} for k, r in current.items()}
    body = json.dumps(
        {"generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "issues": slim},
        ensure_ascii=False,
        indent=1,
    )
    with open(state, "w", encoding="utf-8", newline="") as handle:
        handle.write(body)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", help="workspace directory (default: $PR_HUNTER_ROOT or ~/.pr-hunter)")
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--touched", action="store_true", help="also report new replies on watched issues")
    parser.add_argument("--window-days", type=int, help="override config issue_window_days")
    parser.add_argument("--no-occupancy-filter", action="store_true")
    args = parser.parse_args()

    root = workspace_root(args.root)
    base = root
    state = base / "state" / "issues.json"
    footprint = base / "state" / "footprint.json"

    try:
        cfg = load_config(root)
    except Exception as exc:  # noqa: BLE001
        print(f"SCAN_FAILED: {exc}")
        return 1

    if (cfg.get("source") or {}).get("watchlist_issues") is False:
        print("NO_SCAN source.watchlist_issues is off")
        return 0

    blacklist = {repo.lower() for repo in (cfg.get("blacklist") or [])}
    watchlist = [r for r in (cfg.get("watchlist") or []) if r.lower() not in blacklist]
    window_days = int(args.window_days or cfg.get("issue_window_days") or 45)

    occupied_n = 0
    occ_note = " occ_source=disabled"
    if not args.no_occupancy_filter:
        occupied, occ_source = occupied_repos(footprint)
        if occupied:
            before = len(watchlist)
            watchlist = [r for r in watchlist if r.lower() not in occupied]
            occupied_n = before - len(watchlist)
        occ_note = f" skipped_occupied={occupied_n} occ_source={occ_source}"

    if not watchlist:
        if not (cfg.get("watchlist") or []):
            reason = "the watchlist is empty (add repos with setup.py --add-watchlist)"
        else:
            reason = "every watched repo is blacklisted or already holds an open PR of ours"
        print(f"NO_SCAN {reason}{occ_note}")
        return 0

    current: dict[str, dict] = {}
    failed: list[str] = []
    for repo in watchlist:
        try:
            for row in fetch_repo_issues(repo, window_days, by_created=not args.touched):
                current[f"{repo}#{row['number']}"] = row
        except Exception as exc:  # noqa: BLE001 - one repo must not kill the sweep
            failed.append(f"{repo}: {str(exc)[:80]}")

    if not current and failed:
        print(f"SCAN_FAILED: all {len(failed)} repos failed")
        for line in failed[:3]:
            print(f"  ! {line}")
        return 1

    prev = load_prev(state)

    # Never persist a partial sweep: a repo that failed midway would drop its
    # tail from the baseline and the next round would libel those issues as new.
    if failed and args.save:
        print(f"WARN partial sweep ({len(failed)} repo(s) failed) -- baseline NOT saved")

    if args.full or not prev:
        print(f"TOTAL {len(current)} open issues in {len(watchlist)} repos (baseline {'absent' if not prev else 'ignored'}){occ_note}")
        ordered = sorted(current, key=lambda k: current[k]["updated_at"] or "", reverse=True)[:MAX_PRINT_BASE]
        for key in ordered:
            row = current[key]
            print(f"  {key}\t{(row['updated_at'] or '')[:10]}\tc={row['comments']}\t{row['title']}")
        if args.save and not failed and not args.touched:
            save(state, current)
        return 0

    new = sorted(set(current) - set(prev), key=lambda k: current[k]["created_at"] or "", reverse=True)
    touched = sorted(
        k for k in set(current) & set(prev)
        if current[k]["updated_at"] != prev[k]["updated_at"] or current[k]["comments"] != prev[k]["comments"]
    )

    if not (new or touched):
        print(f"NO_CHANGE total={len(current)} repos={len(watchlist)}{occ_note}")
        if args.save and not failed and not args.touched:
            save(state, current)
        return 0

    if not (new or args.touched):
        print(f"NO_NEW_ISSUE total={len(current)} repos={len(watchlist)} updated={len(touched)}{occ_note}")
        if args.save and not failed and not args.touched:
            save(state, current)
        return 0

    print(f"ISSUES_CHANGED total={len(current)} repos={len(watchlist)} new={len(new)} updated={len(touched)}{occ_note}")
    for key in new[:MAX_PRINT_NEW]:
        row = current[key]
        lb = ("[" + "/".join(row["labels"]) + "] ") if row["labels"] else ""
        print(f"  + {key}\t{(row['created_at'] or '')[:10]}\tc={row['comments']}\t{lb}{row['title']}")
    if args.touched and touched:
        for key in touched[:MAX_PRINT_UPDATED]:
            old, row = prev[key], current[key]
            print(f"  ~ {key}\t{(old['updated_at'] or '')[:10]}->{(row['updated_at'] or '')[:10]}\tc={old['comments']}->{row['comments']}\t{row['title'][:80]}")
        if len(touched) > MAX_PRINT_UPDATED:
            print(f"  ... {len(touched) - MAX_PRINT_UPDATED} more edited (churn, oldest dropped)")
    if len(new) > MAX_PRINT_NEW:
        # Never leave a candidate invisible, even past the detail budget.
        print(f"  ... {len(new) - MAX_PRINT_NEW} more new (oldest dropped from detail):")
        for key in new[MAX_PRINT_NEW:]:
            row = current[key]
            print(f"  . {key}\t{(row['created_at'] or '')[:10]}\tc={row['comments']}\t{row['title'][:70]}")
    for line in failed[:3]:
        print(f"  ! {line}")

    if args.save and not failed and not args.touched:
        save(state, current)
    return 3


if __name__ == "__main__":
    sys.exit(main())
