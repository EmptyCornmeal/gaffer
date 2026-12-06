"""What a public build may publish, and the check that it published nothing else.

The repository and its Pages site are public. A personalised build (an entry id
configured, see ``config.Settings.build_mode``) produces the manager's squad,
bank, transfer plans, chip plans, league tables and rival squads. Those belong on
a private machine, never in ``data/`` on ``main``.

So a GENERIC build -- the one the public refresh workflow runs -- writes none of
the manager artifacts below, nulls the personal fields of ``meta.json`` and does
not persist the per-entry state tables. ``python -m gaffer.privacy`` is the gate
that fails a publish if any of it comes back. Personalised builds on a private
machine are unaffected.

Standard library only, so the check can run before anything is installed.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

#: Artifacts that only exist to describe one manager's squad, leagues or
#: decisions. A generic build writes none of them; the public tree tracks none.
MANAGER_ARTIFACTS: tuple[str, ...] = (
    "my_team.json", "plan.json", "strategy.json", "decision.json",
    "live.json", "review.json", "verdict.json",
)

#: Per-entry state that ``store.persist`` would otherwise carry between runs.
MANAGER_STATE: tuple[str, ...] = ("decisions.ndjson", "reviews.ndjson")

#: The persisted tables behind MANAGER_STATE. Skipped by a generic dump.
MANAGER_TABLES: tuple[str, ...] = ("decision_snapshots", "gw_reviews")

#: ``meta.json`` keys that describe the manager's account. Always null in a
#: generic build (``entry_id`` null and ``league_ids`` empty are checked apart).
PERSONAL_META_FIELDS: tuple[str, ...] = (
    "entry_name", "manager_name", "overall_rank", "overall_points",
    "bank", "bank_source", "bank_exact", "team_value", "active_chip",
    "free_transfers", "free_transfers_source",
    "selling_prices_total", "selling_prices_exact", "selling_price_confidence",
    "squad_retrieved_at", "squad_source_event",
)

#: Every path, relative to the repository root, that must never be tracked.
PUBLIC_DATA_DIRS: tuple[str, ...] = ("data", "web/public/data")


def forbidden_paths() -> list[str]:
    out = [f"{d}/{name}" for d in PUBLIC_DATA_DIRS for name in MANAGER_ARTIFACTS]
    out += [f"data/state/{name}" for name in MANAGER_STATE]
    return out


def check_data_dir(data_dir: Path | str) -> list[str]:
    """Problems with one directory of artifacts that is about to be published."""
    d = Path(data_dir)
    problems: list[str] = []
    for name in MANAGER_ARTIFACTS:
        if (d / name).exists():
            problems.append(f"{d / name}: manager artifact present in a public build")
    for name in MANAGER_STATE:
        if (d / "state" / name).exists():
            problems.append(f"{d / 'state' / name}: manager state present in a public build")
    meta_path = d / "meta.json"
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return problems + [f"{meta_path}: missing"]
    except (OSError, ValueError) as exc:
        return problems + [f"{meta_path}: unreadable ({type(exc).__name__})"]
    if not isinstance(meta, dict):
        return problems + [f"{meta_path}: not an object"]
    if meta.get("build_mode") != "generic":
        problems.append(f"{meta_path}: build_mode is {meta.get('build_mode')!r}, "
                        "a public build must be 'generic'")
    if meta.get("entry_id") is not None:
        problems.append(f"{meta_path}: entry_id is set")
    if meta.get("league_ids"):
        problems.append(f"{meta_path}: league_ids is not empty")
    for key in PERSONAL_META_FIELDS:
        if meta.get(key) not in (None, "", [], {}):
            problems.append(f"{meta_path}: personal field {key!r} is set")
    return problems


def check_tracked(repo_root: Path | str = ".", *, staged: bool = False) -> list[str]:
    """Forbidden paths that git tracks (or, with ``staged``, is about to commit)."""
    cmd = (["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"]
           if staged else ["git", "ls-files"])
    out = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True,
                         check=True).stdout.split()
    bad = set(forbidden_paths())
    return [f"{p}: manager file is {'staged' if staged else 'tracked'}"
            for p in out if p in bad]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Fail if a public build would publish manager data")
    ap.add_argument("--data-dir", action="append", default=[],
                    help="artifact directory to check (repeatable)")
    ap.add_argument("--tracked", action="store_true",
                    help="also fail if git tracks any manager file")
    ap.add_argument("--staged", action="store_true",
                    help="also fail if any manager file is staged for commit")
    args = ap.parse_args(argv)

    problems: list[str] = []
    for d in args.data_dir:
        problems += check_data_dir(d)
    if args.tracked:
        problems += check_tracked()
    if args.staged:
        problems += check_tracked(staged=True)
    for p in problems:
        print(f"PRIVACY: {p}")
    if problems:
        print(f"privacy check FAILED: {len(problems)} problem(s)")
        return 1
    print("privacy check passed: no manager data in the public build")
    return 0


if __name__ == "__main__":
    sys.exit(main())
