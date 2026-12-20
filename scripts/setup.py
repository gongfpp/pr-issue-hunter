#!/usr/bin/env python3
"""Create or update the workspace for the pr-issue-hunter skill.

Run `setup.py --check` first (step 1 of the onboarding interview: environment
only), then once the interview answers are in, run it with the flags below.

  python3 setup.py --check
  python3 setup.py --mode branch --confirm ask --sources own,watchlist_issues \
      --actions fix_existing_issue --watchlist owner/repo,owner/repo2 \
      --blacklist owner/repo3 --cadence-hours 12
  python3 setup.py --add-watchlist owner/repo4        # append, keeps the rest
  python3 setup.py --mode submit --confirm auto       # explicit upgrade
  python3 setup.py --mark-first-round-done            # after the observe-only round

Workspace layout (default `~/.pr-hunter`, override with --root or $PR_HUNTER_ROOT):
  config.json   state/   reports/   NOTES.md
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
    "observe": "Read and report only. No local edits, no comments, no PRs.",
    "propose": "Investigate deeply and write a plan/diagnosis. No code changes, no public actions.",
    "branch": "Fix locally on a branch and verify; ask before every push/PR/comment.",
    "submit": "May push, comment and open PRs; `confirm` decides whether each action is asked first.",
}

SOURCES = ("own", "watchlist_issues", "code_hunting")
ACTIONS = ("fix_existing_issue", "file_issue", "issue_plus_pr")
CONFIRMS = ("ask", "auto")
DISCLOSURES = ("disclose", "skip")

DEFAULTS = {
    "login": "",
    "mode": "branch",
    "confirm": "ask",
    "source": {"own": True, "watchlist_issues": True, "code_hunting": False},
    "action": {"fix_existing_issue": True, "file_issue": False, "issue_plus_pr": False},
    "disclosure": "disclose",
    "cadence_hours": 12,
    "watchlist": [],
    "blacklist": [],
    "avoid_industries": [],
    "issue_window_days": 45,
    "max_open_prs_per_repo": 1,
    "report_language": "zh",
    "first_round_done": False,
    "preferences": {
        "allow_wording_or_translation_prs": False,
        "require_local_repro": True,
        "notes_cap_bytes": 12288,
    },
    "notes": [
        {"path": "NOTES.md", "cap_bytes": 12288},
        {"path": "NOTES-appendix.md", "cap_bytes": None},
    ],
}


def workspace_base(explicit: str | None) -> Path:
    """`--root` > $PR_HUNTER_ROOT > ~/.pr-hunter. Never the current directory:
    a public skill must not drop its state into whatever repo the user is in."""
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get("PR_HUNTER_ROOT")
    return Path(env).expanduser().resolve() if env else (Path.home() / ".pr-hunter")


def gh_bin() -> str | None:
    return os.environ.get("GH_BIN") or shutil.which("gh")


def run(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, ((proc.stdout or "") + (proc.stderr or "")).strip()


def env_checks() -> list[tuple[str, bool, str]]:
    """(name, ok, detail) — every line is something the user can act on."""
    rows: list[tuple[str, bool, str]] = []
    gh = gh_bin()
    if not gh:
        rows.append(("gh", False, "not found on PATH — install GitHub CLI (https://cli.github.com) or set GH_BIN"))
    else:
        rc, out = run([gh, "--version"])
        rows.append(("gh", rc == 0, (out.splitlines()[0] if out else "found")))
        rc, out = run([gh, "auth", "status"])
        rows.append(("gh auth", rc == 0, out.splitlines()[0] if out else ("ok" if rc == 0 else "not logged in — run `gh auth login`")))
        if rc == 0:
            rc2, user = run([gh, "api", "user", "--jq", ".login"])
            rows.append(("login", rc2 == 0 and bool(user), user or "cannot resolve — check `gh auth login`"))
            scopes = [line.strip() for line in out.splitlines() if "scopes" in line.lower()]
            has_repo = any("'repo'" in line or '"repo"' in line for line in scopes)
            rows.append(("scopes", has_repo, scopes[0] if scopes else "not reported by gh; need `repo` to fork/push"))
            rc3, rl = run([gh, "api", "rate_limit", "--jq", ".resources.search.remaining"])
            rows.append(("search quota", rc3 == 0, f"{rl or '?'} remaining (30/min)"))
    git = shutil.which("git")
    if not git:
        rows.append(("git", False, "not found — install git"))
    else:
        rc, out = run([git, "--version"])
        rows.append(("git", rc == 0, out or "found"))
        for key in ("user.name", "user.email"):
            rc, out = run([git, "config", "--get", key])
            rows.append((f"git {key}", rc == 0 and bool(out), out or "unset — commits would be rejected or misattributed"))
    rc, out = run([git or "git", "config", "--get-all", "credential.helper"]) if git else (1, "")
    rows.append(("push auth", True, out.replace("\n", ", ") if out else "no credential helper found — run `gh auth setup-git` or use SSH"))
    return rows


def print_checks(rows: list[tuple[str, bool, str]]) -> int:
    bad = 0
    for name, ok, detail in rows:
        if not ok:
            bad += 1
        print(f"  [{'OK' if ok else 'WARN'}] {name:16} {detail}")
    print(f"env check: {'all good' if bad == 0 else f'{bad} item(s) need attention'}")
    return 0 if bad == 0 else 1


def detect_login() -> str:
    gh = gh_bin()
    if not gh:
        return ""
    rc, out = run([gh, "api", "user", "--jq", ".login"])
    return out.strip() if rc == 0 else ""


def split_csv(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", help="workspace directory (default: $PR_HUNTER_ROOT or ~/.pr-hunter)")
    parser.add_argument("--check", action="store_true", help="run the environment checks only, write nothing")
    parser.add_argument("--login", help="GitHub login to watch; omit to auto-detect")
    parser.add_argument("--mode", choices=sorted(MODES))
    parser.add_argument("--confirm", choices=CONFIRMS, help="ask before every public action, or auto after gates pass")
    parser.add_argument("--sources", help="comma list of: " + ",".join(SOURCES))
    parser.add_argument("--actions", help="comma list of: " + ",".join(ACTIONS))
    parser.add_argument("--disclosure", choices=DISCLOSURES, help="what to do when a repo requires AI disclosure")
    parser.add_argument("--cadence-hours", type=int)
    parser.add_argument("--window-days", type=int)
    parser.add_argument("--watchlist", help="comma-separated owner/repo list (replaces the current one)")
    parser.add_argument("--add-watchlist", help="comma-separated owner/repo list (appended)")
    parser.add_argument("--blacklist", help="comma-separated owner/repo list (replaces the current one)")
    parser.add_argument("--add-blacklist", help="comma-separated owner/repo list (appended)")
    parser.add_argument("--avoid-industries", help="comma list of fields the user refuses to work in")
    parser.add_argument("--language", choices=("zh", "en"))
    parser.add_argument("--max-open-prs", type=int)
    parser.add_argument("--allow-wording-prs", action="store_true", help="override the default: wording/translation PRs allowed")
    parser.add_argument("--mark-first-round-done", action="store_true")
    parser.add_argument("--reset", action="store_true", help="discard the existing config and start from defaults")
    args = parser.parse_args()

    if args.check:
        return print_checks(env_checks())

    base = workspace_base(args.root)
    config_path = base / "config.json"
    base.mkdir(parents=True, exist_ok=True)
    (base / "state").mkdir(exist_ok=True)
    (base / "reports").mkdir(exist_ok=True)

    if config_path.exists() and not args.reset:
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        print(f"config updated: {config_path}")
    else:
        cfg = json.loads(json.dumps(DEFAULTS))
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
    if args.confirm:
        cfg["confirm"] = args.confirm
    if args.sources is not None:
        wanted = set(split_csv(args.sources))
        cfg["source"] = {name: name in wanted for name in SOURCES}
    if args.actions is not None:
        wanted = set(split_csv(args.actions))
        cfg["action"] = {name: name in wanted for name in ACTIONS}
    if args.disclosure:
        cfg["disclosure"] = args.disclosure
    if args.cadence_hours:
        cfg["cadence_hours"] = args.cadence_hours
    if args.window_days:
        cfg["issue_window_days"] = args.window_days
    if args.language:
        cfg["report_language"] = args.language
    if args.max_open_prs:
        cfg["max_open_prs_per_repo"] = args.max_open_prs
    if args.watchlist is not None:
        cfg["watchlist"] = split_csv(args.watchlist)
    if args.add_watchlist:
        cfg["watchlist"] = sorted({*(cfg.get("watchlist") or []), *split_csv(args.add_watchlist)})
    if args.blacklist is not None:
        cfg["blacklist"] = split_csv(args.blacklist)
    if args.add_blacklist:
        cfg["blacklist"] = sorted({*(cfg.get("blacklist") or []), *split_csv(args.add_blacklist)})
    if args.avoid_industries is not None:
        cfg["avoid_industries"] = split_csv(args.avoid_industries)
    prefs = cfg.setdefault("preferences", {})
    if args.allow_wording_prs:
        prefs["allow_wording_or_translation_prs"] = True
    if args.mark_first_round_done:
        cfg["first_round_done"] = True

    overlap = {r.lower() for r in cfg.get("watchlist") or []} & {r.lower() for r in cfg.get("blacklist") or []}
    if overlap:
        print(f"  ! in both lists, blacklist wins: {', '.join(sorted(overlap))}")

    if cfg.get("mode") == "submit" and cfg.get("confirm") == "auto":
        print("  ! mode=submit + confirm=auto: public actions will be posted without asking")

    config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"login      : {cfg.get('login') or '(unresolved)'}")
    print(f"mode       : {cfg.get('mode')} -- {MODES.get(cfg.get('mode', ''), '?')}")
    print(f"confirm    : {cfg.get('confirm')} ({'ask before every public action' if cfg.get('confirm') == 'ask' else 'auto after gates pass'})")
    src = cfg.get("source") or {}
    print(f"source     : {', '.join(k for k, v in src.items() if v) or '(none)'}")
    act = cfg.get("action") or {}
    print(f"actions    : {', '.join(k for k, v in act.items() if v) or '(none)'}")
    print(f"disclosure : {cfg.get('disclosure')} (only for repos that REQUIRE disclosure; a forbidding repo is read-only)")
    print(f"cadence    : every {cfg.get('cadence_hours')} h")
    print(f"window     : {cfg.get('issue_window_days')} days")
    print(f"watchlist  : {len(cfg.get('watchlist') or [])} repo(s)")
    print(f"blacklist  : {len(cfg.get('blacklist') or [])} repo(s)")
    print(f"workspace  : {base}")
    print("environment:")
    print_checks(env_checks())
    return 0


if __name__ == "__main__":
    sys.exit(main())
