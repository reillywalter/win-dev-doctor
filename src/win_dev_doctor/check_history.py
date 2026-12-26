"""Persist and query the previous `wdd check` status snapshot for `--changed` / `--failed`."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from win_dev_doctor.models import CheckResult, Status
from win_dev_doctor.user_paths import user_home

_ISSUE_STATUSES = frozenset({Status.WARN.value, Status.FAIL.value})


@dataclass(frozen=True, slots=True)
class CheckSnapshot:
    """Recorded check outcomes from the previous `wdd check` run."""

    statuses: dict[str, str]
    changed: tuple[str, ...]

    @property
    def failing_ids(self) -> set[str]:
        return {cid for cid, st in self.statuses.items() if st in _ISSUE_STATUSES}

    @property
    def changed_ids(self) -> set[str]:
        if self.changed:
            return set(self.changed)
        return self.failing_ids


def default_snapshot_path(env: Mapping[str, str] | None = None) -> Path:
    """Return the path used to store the last check snapshot."""
    source = os.environ if env is None else env
    override = source.get("WDD_SNAPSHOT_PATH", "").strip()
    if override:
        return Path(override)
    return user_home(source) / ".cache" / "win-dev-doctor" / "last-check.json"


def load_check_snapshot(path: Path | None = None) -> CheckSnapshot | None:
    """Load the previously saved check snapshot, or return None if missing/invalid."""
    target = default_snapshot_path() if path is None else path
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict):
        return None
    raw_statuses = raw.get("statuses")
    if not isinstance(raw_statuses, dict):
        return None
    statuses: dict[str, str] = {}
    valid_values = {s.value for s in Status}
    for key, val in raw_statuses.items():
        if isinstance(key, str) and key and isinstance(val, str) and val in valid_values:
            statuses[key.lower()] = val
    raw_changed = raw.get("changed", [])
    changed = tuple(
        item.lower()
        for item in raw_changed
        if isinstance(item, str) and item
    ) if isinstance(raw_changed, list) else ()
    return CheckSnapshot(statuses=statuses, changed=changed)


def save_check_snapshot(results: Sequence[CheckResult], path: Path | None = None) -> Path | None:
    """Persist check results, computing which check IDs changed status since the prior snapshot.

    Merges partial runs into the existing snapshot so statuses for skipped checks are preserved.
    Returns the written path, or None if the filesystem is not writable.
    """
    target = default_snapshot_path() if path is None else path
    prior = load_check_snapshot(target)
    merged: dict[str, str] = dict(prior.statuses) if prior is not None else {}
    changed: list[str] = []

    for res in results:
        cid = res.check_id.strip().lower()
        new_status = res.status.value
        old_status = merged.get(cid)
        if old_status is not None and old_status != new_status:
            changed.append(cid)
        merged[cid] = new_status

    payload = {
        "statuses": merged,
        "changed": changed,
    }
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    except OSError:
        return None
    return target
