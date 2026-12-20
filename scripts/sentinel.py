#!/usr/bin/env python3
"""Footprint sentinel: tell a recurring round whether anything of OURS moved.

Why this exists
---------------
A full sweep of "my open PRs plus every watched repo" costs dozens of API calls
per round, while most rounds have nothing to act on. This script reduces the
question "is there anything to do?" to two search calls plus one local diff.

Both sides of our footprint are covered: open PRs we authored, and open issues
we authored. A PR-only query never sees a maintainer replying to our issue, so
that side goes silent forever; issues and PRs share one number space, so a
`owner/repo#123` key stays unique across both.

Usage
-----
  python sentinel.py --save           # diff against last snapshot, then persist
  python sentinel.py                  # diff only (read-only)
  python sentinel.py --full --save    # rebuild the baseline from scratch

Exit codes
----------
  0  nothing moved  -> the round can end immediately
  3  something moved (new, closed/merged, new comment, checks finished)
  1  failure (gh missing, auth broken, API error) -> fall back to a manual sweep

Config
------
Reads <workspace>/config.json (default workspace: ~/.pr-hunter, override with
--root or $PR_HUNTER_ROOT; see assets/config.template.json). `login` empty means
"ask gh who I am". `blacklist` repos are dropped before any row is recorded, so
a repo the user pulled stays pulled. When `source.own` is false the sentinel
reports nothing and exits 0.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = 1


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


class Gh:
    def __init__(self) -> None:
        self.bin = gh_binary()

    def json(self, args: list[str]) -> dict:
        proc = subprocess.run(
            [self.bin, *args],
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


def resolve_login(gh: Gh, cfg: dict, override: str | None) -> str:
    if override:
        return override
    login = (cfg.get("login") or "").strip()
    if login:
        return login
    payload = gh.json(["api", "user"])
    login = (payload.get("login") or "").strip()
    if not login:
        raise RuntimeError("cannot resolve the GitHub login (set login in config or run `gh auth login`)")
    return login


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_prev(state: Path) -> tuple[dict[str, dict], int]:
    if not state.exists():
        return {}, 0
    try:
        body = json.loads(state.read_text(encoding="utf-8"))
    except Exception:  # a corrupt snapshot must not block the round
        return {}, 0
    return body.get("items", {}), int(body.get("schema", 1))


def save(state: Path, current: dict[str, dict], counts: dict[str, int], login: str) -> None:
    state.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(
        {
            "generated_at": now_utc(),
            "schema": SCHEMA,
            "login": login,
            "counts": counts,
            "items": current,
        },
        ensure_ascii=False,
        indent=1,
    )
    with open(state, "w", encoding="utf-8", newline="") as handle:
        handle.write(body)


def fetch_open_items(
    gh: Gh,
    login: str,
    blacklist: set[str],
    prev: dict[str, dict],
) -> tuple[dict[str, dict], dict[str, int], int, list[str]]:
    """One search per side.

    The PR side is the job: a failure there is fatal and the round must fall
    back to a manual sweep. The issue side is best-effort; on failure its
    previous rows are carried forward, so a flaky call can neither look like
    "all my issues were closed" nor fabricate an `added` burst next round.
    """
    queries = (
        ("pr", f"is:pr is:open author:{login}"),
        ("issue", f"is:issue is:open author:{login}"),
    )
    out: dict[str, dict] = {}
    counts = {"pr": 0, "issue": 0}
    skipped = 0
    degraded: list[str] = []
    for kind, query in queries:
        try:
            payload = gh.json(
                ["api", "--method", "GET", "search/issues", "-f", f"q={query}", "-f", "per_page=100"]
            )
        except Exception as exc:  # noqa: BLE001 - see docstring
            if kind == "pr":
                raise
            degraded.append(f"{kind}: {str(exc)[:120]}")
            for key, row in prev.items():
                if row.get("kind") == kind:
                    out[key] = row
                    counts[kind] += 1
            continue
        for item in payload.get("items", []):
            parts = (item.get("repository_url") or "").rstrip("/").split("/")
            if len(parts) < 2:
                continue
            repo = f"{parts[-2]}/{parts[-1]}"
            if repo.lower() in blacklist:
                skipped += 1
                continue
            key = f"{repo}#{item['number']}"
            out[key] = {
                "kind": kind,
                "repo": repo,
                "number": item["number"],
                "updated_at": item.get("updated_at"),
                "comments": item.get("comments"),
                "title": (item.get("title") or "")[:90],
                "url": item.get("html_url"),
            }
            counts[kind] += 1
    return out, counts, skipped, degraded


def graphql_batch(gh: Gh, keys: list[str]) -> dict[str, dict]:
    """One batched call, only for PRs that already changed. Never fatal."""
    if not keys:
        return {}
    blocks, index = [], {}
    for i, key in enumerate(keys):
        repo, number = key.rsplit("#", 1)
        owner, name = repo.split("/", 1)
        alias = f"p{i}"
        index[alias] = key
        blocks.append(
            f'  {alias}: repository(owner: "{owner}", name: "{name}") {{'
            f" pullRequest(number: {number}) {{"
            " mergeable mergeStateStatus reviewDecision isDraft"
            " commits(last: 1) { nodes { commit { statusCheckRollup { state } } } }"
            " } }"
        )
    query = "query {\n" + "\n".join(blocks) + "\n}"
    try:
        payload = gh.json(["api", "graphql", "-f", f"query={query}"])
    except Exception as exc:  # noqa: BLE001 - degrade, never block the round
        return {"__error__": {"message": str(exc)[:200]}}

    detail: dict[str, dict] = {}
    for alias, key in index.items():
        node = (payload.get("data") or {}).get(alias) or {}
        pr = node.get("pullRequest") or {}
        nodes = ((pr.get("commits") or {}).get("nodes") or [{}])
        commit = (nodes[0] or {}).get("commit") or {}
        detail[key] = {
            "mergeable": pr.get("mergeable"),
            "merge_state": pr.get("mergeStateStatus"),
            "review": pr.get("reviewDecision"),
            "draft": pr.get("isDraft"),
            "checks": (commit.get("statusCheckRollup") or {}).get("state"),
        }
    return detail


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", help="workspace directory (default: $PR_HUNTER_ROOT or ~/.pr-hunter)")
    parser.add_argument("--login", help="GitHub login to watch (default: config, then `gh api user`)")
    parser.add_argument("--save", action="store_true", help="persist the current state")
    parser.add_argument("--full", action="store_true", help="print every open item")
    args = parser.parse_args()

    root = workspace_root(args.root)
    state = root / "state" / "footprint.json"

    try:
        gh = Gh()
        cfg = load_config(root)
        if (cfg.get("source") or {}).get("own") is False:
            print("NO_CHANGE total=0 (own tracking is off: source.own=false)")
            return 0
        login = resolve_login(gh, cfg, args.login)
    except Exception as exc:  # noqa: BLE001
        print(f"SENTINEL_FAILED: {exc}")
        return 1

    blacklist = {repo.lower() for repo in (cfg.get("blacklist") or [])}
    prev, prev_schema = load_prev(state)

    try:
        current, counts, skipped, degraded = fetch_open_items(gh, login, blacklist, prev)
    except Exception as exc:  # noqa: BLE001
        print(f"SENTINEL_FAILED: {exc}")
        return 1

    for note in degraded:
        print(f"  ! degraded {note}")
    tail = f" (blacklisted skipped={skipped})" if skipped else ""
    sides = f"pr={counts['pr']} issue={counts['issue']}"

    if args.full or not prev:
        print(f"TOTAL {len(current)} open ({sides}){tail} (baseline {'absent' if not prev else 'ignored'})")
        for key in sorted(current):
            row = current[key]
            print(f"  [{row.get('kind', 'pr')}] {key}\t{row.get('updated_at')}\tc={row.get('comments')}\t{row.get('title')}")
        if args.save:
            save(state, current, counts, login)
        return 0

    added = sorted(set(current) - set(prev))
    # A repo the user just blacklisted disappears from the fetch, not from
    # reality: reporting it as "closed or merged" is a false statement that sends
    # the agent hunting for a merge that never happened.
    gone = sorted(
        key for key in set(prev) - set(current)
        if (prev[key].get("repo") or "").lower() not in blacklist
    )
    # Schema upgrade: those issues were always there; this is just the first
    # snapshot able to see them. Absorb instead of reporting a fake burst.
    absorbed: list[str] = []
    if prev_schema < SCHEMA:
        absorbed = [k for k in added if current[k].get("kind") == "issue"]
        added = [k for k in added if k not in absorbed]
    changed = sorted(
        key
        for key in set(current) & set(prev)
        if current[key].get("updated_at") != prev[key].get("updated_at")
        or current[key].get("comments") != prev[key].get("comments")
    )

    if not (added or gone or changed):
        if absorbed:
            print(f"  · absorbed {len(absorbed)} pre-existing issue(s) into baseline")
        print(f"NO_CHANGE total={len(current)} ({sides}){tail}")
        if args.save:
            save(state, current, counts, login)
        return 0

    touched = [k for k in added + changed if current[k].get("kind", "pr") == "pr"]
    detail = graphql_batch(gh, touched)

    print(
        f"CHANGED total={len(current)} ({sides}) added={len(added)} gone={len(gone)}"
        f" updated={len(changed)}{tail}"
    )
    if absorbed:
        print(f"  · absorbed {len(absorbed)} pre-existing issue(s) into baseline")
    for key in added:
        row = current[key]
        print(f"  + [{row.get('kind', 'pr')}] {key}\t{row.get('updated_at')}\t{row.get('title')}")
    for key in gone:
        row = prev[key]
        print(f"  - [{row.get('kind', 'pr')}] {key}\t{row.get('updated_at')}\t(closed or merged)")
    for key in changed:
        row, extra = current[key], detail.get(key) or {}
        bits = []
        if extra.get("checks"):
            bits.append(f"checks={extra['checks']}")
        if extra.get("merge_state"):
            bits.append(f"merge={extra['merge_state']}")
        if extra.get("review"):
            bits.append(f"review={extra['review']}")
        if extra.get("draft"):
            bits.append("draft")
        suffix = ("  " + " ".join(bits)) if bits else ""
        print(f"  ~ [{row.get('kind', 'pr')}] {key}\t{prev[key].get('updated_at')} -> {row.get('updated_at')}{suffix}")
    if "__error__" in detail:
        print(f"  ! graphql degraded: {detail['__error__']['message']}")

    if args.save:
        save(state, current, counts, login)
    return 3


if __name__ == "__main__":
    sys.exit(main())
