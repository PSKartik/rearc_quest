#!/usr/bin/env python3
"""Sync the flat files in a download.bls.gov time-series directory into a
Unity Catalog Volume.

The remote file list is discovered dynamically from the directory index page
(no filenames are hardcoded). Each run syncs additions, updates and deletions
while never re-downloading unchanged files:

  * new remote file          -> downloaded
  * size/mtime changed        -> re-downloaded (atomic replace)
  * unchanged                -> skipped entirely (verified against a manifest)
  * gone from the index      -> deleted locally (only files this script tracks)

The manifest (_sync_manifest.json in the destination) records each synced
file's byte size and the mtime shown in the remote index, so unchanged files
are skipped without a single HTTP byte transfer.

download.bls.gov blocks requests without a browser-like/identifying
User-Agent (HTTP 403), so a compliant User-Agent identifying the operator is
sent with every request.

The same script also fetches the US national population time series and
stores its RAW JSON payload in the same volume as population_raw.json.
Primary source is the Data USA tesseract API (per its current docs);
if that API is unavailable it falls back to the World Bank indicators
API (documented, key-free) and records which source produced the payload
in _population_meta.json alongside it.

The package is split by concern (constants, errors, http_client, listing,
manifest, population); this file stays the single executable main entry.

Usage:
    python src/ingestion/sync_bls_pr.py        # sync with defaults
    python sync_bls_pr.py --list-only           # show the remote listing only
    python sync_bls_pr.py --skip-bls            # population JSON only
    python sync_bls_pr.py --skip-population     # BLS flat files only
    python sync_bls_pr.py --url https://download.bls.gov/pub/time.series/ap/ \
                          --dest /Volumes/main/rearc_quest/raw_landing
"""

import argparse
import concurrent.futures
import os
import sys

# This is the executable MAIN entry of the src/ingestion package. Make sure
# sibling modules resolve no matter how we are invoked: as a script from any
# working directory, or via a flat/namespace import.
_INGESTION_DIR = os.path.dirname(os.path.abspath(__file__))
if _INGESTION_DIR not in sys.path:
    sys.path.insert(0, _INGESTION_DIR)

from constants import (  # noqa: E402
    DEFAULT_DEST,
    DEFAULT_URL,
    DEFAULT_USER_AGENT,
    MANIFEST_NAME,
    MAX_WORKERS,
)
from errors import SyncError  # noqa: E402
from http_client import download, http_get_bytes  # noqa: E402
from listing import parse_listing  # noqa: E402
from manifest import load_manifest, plan_sync, save_manifest  # noqa: E402
from population import sync_population  # noqa: E402

# Back-compat re-exports: the public surface this module always had (the
# unit tests import these names from here).
__all__ = [
    "SyncError", "http_get_bytes", "download", "parse_listing",
    "load_manifest", "save_manifest", "plan_sync", "sync_population",
    "sync", "main", "MANIFEST_NAME",
]


def sync(base_url, dest, user_agent, list_only=False):
    entries = parse_listing(http_get_bytes(base_url, user_agent).decode("utf-8", errors="replace"), base_url)
    if not entries:
        raise SyncError(f"no files found in the index of {base_url}")

    print(f"Remote listing: {len(entries)} files in {base_url}")
    for name, meta in sorted(entries.items()):
        print(f"  {name:<28} {meta['size']:>10} bytes  mtime {meta['last_modified']}")
    if list_only:
        return

    os.makedirs(dest, exist_ok=True)
    manifest = load_manifest(dest)

    plan = plan_sync(entries, manifest)
    added, updated, unchanged, deleted = (
        plan["added"], plan["updated"], plan["unchanged"], plan["deleted"],
    )
    to_download = plan["to_download"]
    failed = []

    # Deletions: files previously synced by this script but no longer listed.
    for name in plan["deleted"]:
        path = os.path.join(dest, name)
        try:
            if os.path.exists(path):
                os.remove(path)
                print(f"deleted {name} (removed upstream)")
            else:
                print(f"deleted {name} (already absent locally)")
            del manifest[name]
        except OSError as exc:
            failed.append((name, str(exc)))
            print(f"FAILED to delete {name}: {exc}", file=sys.stderr)

    # Additions and updates, decided by plan_sync from manifest size/mtime.
    for remote in to_download:
        state = "updated" if remote["name"] in updated else "new"
        print(f"queued {remote['name']}: {state}")

    if not to_download:
        print("All files unchanged; nothing to download.")
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            futures = {
                pool.submit(download, remote, dest, user_agent): remote["name"]
                for remote in to_download
            }
            for fut in concurrent.futures.as_completed(futures):
                name = futures[fut]
                try:
                    fut.result()
                    manifest[name] = {
                        "size": entries[name]["size"],
                        "last_modified": entries[name]["last_modified"],
                    }
                    print(f"downloaded {name}")
                except Exception as exc:  # keep other files going
                    failed.append((name, str(exc)))
                    print(f"FAILED {name}: {exc}", file=sys.stderr)

    save_manifest(dest, manifest)

    print(
        f"\nSummary: {len(added)} added, {len(updated)} updated, "
        f"{len(unchanged)} unchanged (skipped), {len(deleted)} deleted, {len(failed)} failed"
    )
    if failed:
        for name, err in failed:
            print(f"  FAILED: {name}: {err}", file=sys.stderr)
        raise SyncError(f"{len(failed)} file(s) failed to sync")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=DEFAULT_URL, help="BLS directory index URL")
    parser.add_argument("--dest", default=DEFAULT_DEST, help="destination directory (UC Volume path)")
    parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT,
                        help="identifying User-Agent, e.g. 'YourName your.email@example.com'")
    parser.add_argument("--list-only", action="store_true", help="print the remote listing and exit")
    parser.add_argument("--skip-bls", action="store_true", help="do not sync BLS flat files")
    parser.add_argument("--skip-population", action="store_true",
                        help="do not fetch the population JSON payload")
    args = parser.parse_args(argv)

    if not args.url.endswith("/"):
        args.url += "/"
    try:
        if not args.skip_bls:
            sync(args.url, args.dest, args.user_agent, list_only=args.list_only)
        if not args.skip_population and not args.list_only:
            sync_population(args.dest, args.user_agent)
    except SyncError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
