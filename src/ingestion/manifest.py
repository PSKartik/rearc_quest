"""Manifest I/O and the pure sync-diff planner (plan_sync).

The manifest records each synced file's byte size and index mtime, so
unchanged files are skipped with zero HTTP transfer on re-runs.
"""

import json
import os

from constants import MANIFEST_NAME


def load_manifest(dest):
    path = os.path.join(dest, MANIFEST_NAME)
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def save_manifest(dest, manifest):
    tmp = os.path.join(dest, MANIFEST_NAME + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
    os.replace(tmp, os.path.join(dest, MANIFEST_NAME))


def plan_sync(entries, manifest):
    """Decide additions, updates, skips and deletions — pure, no I/O.

    Given the remote index entries ({name: {size, last_modified, url}}) and
    the current manifest ({name: {size, last_modified}}), returns the sync
    plan: which files are new, updated, unchanged, deleted upstream, and the
    list to download. Unit-tested in tests/test_sync_bls_pr.py.
    """
    deleted = sorted(set(manifest) - set(entries))
    added, updated, unchanged, to_download = [], [], [], []
    for name, meta in sorted(entries.items()):
        known = manifest.get(name)
        if (known
                and known.get("size") == meta["size"]
                and known.get("last_modified") == meta["last_modified"]):
            unchanged.append(name)
            continue
        (updated if known else added).append(name)
        to_download.append({"name": name, **meta})
    return {
        "added": added,
        "updated": updated,
        "unchanged": unchanged,
        "deleted": deleted,
        "to_download": to_download,
    }
