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

Usage:
    python sync_bls_pr.py                       # sync with defaults
    python sync_bls_pr.py --list-only           # show the remote listing only
    python sync_bls_pr.py --url https://download.bls.gov/pub/time.series/ap/ \
                          --dest /Volumes/main/rearc_quest/raw_landing
"""

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urljoin

# BLS asks automated clients to identify themselves; a bare default
# User-Agent (e.g. "Python-urllib/3.x") is rejected with HTTP 403.
DEFAULT_USER_AGENT = "Karthik Pandithar karthik.pandithar32@gmail.com"
DEFAULT_URL = "https://download.bls.gov/pub/time.series/pr/"
DEFAULT_DEST = "/Volumes/main/rearc_quest/raw_landing"
MANIFEST_NAME = "_sync_manifest.json"
CONNECT_TIMEOUT = 30
RETRY_DELAYS = (1, 2, 4)  # seconds, between retry attempts
MAX_WORKERS = 4
CHUNK = 1 << 20  # 1 MiB


class SyncError(RuntimeError):
    pass


def http_get_bytes(url, user_agent):
    """GET a small resource with retries, returning its bytes."""
    last_exc = None
    for attempt in range(len(RETRY_DELAYS) + 1):
        if attempt:
            time.sleep(RETRY_DELAYS[attempt - 1])
        try:
            req = urllib.request.Request(url, headers={"User-Agent": user_agent})
            with urllib.request.urlopen(req, timeout=CONNECT_TIMEOUT) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 403:
                raise SyncError(
                    f"HTTP 403 for {url}: BLS rejected the User-Agent. "
                    "Set --user-agent to 'YourName your.email@example.com'."
                ) from exc
            last_exc = exc
        except (urllib.error.URLError, OSError) as exc:
            last_exc = exc
    raise SyncError(f"GET {url} failed after {len(RETRY_DELAYS) + 1} attempts: {last_exc}")


# An index row looks like:
#   <pre>... 12/8/2026  8:30 AM    102 <A HREF="/pub/time.series/pr/pr.class">pr.class</A><br> ...
# The mtime/size columns are optional (parent-directory rows lack them).
ENTRY_RE = re.compile(
    r"(?i)(?:(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2}\s*(?:am|pm))\s+(\d+)\s+)"  # mtime, size
    r"<a\s+href=\"([^\"]+)\"\s*>([^<]+)</a>"  # href, label
)
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def parse_listing(index_html, base_url):
    """Extract {filename: {size, last_modified}} from the directory index.

    Filenames are taken from the resolved URL (not the label), and every
    entry must resolve under base_url so unrelated links are ignored.
    """
    entries = {}
    for mtime, _clock, size, href, label in ENTRY_RE.findall(index_html):
        url = urljoin(base_url, href)
        if not url.startswith(base_url) or url.endswith("/"):
            continue  # parent/child directories and off-site links
        name = url[len(base_url):]
        if "/" in name or not SAFE_NAME_RE.match(name):
            continue  # only flat files directly inside the directory
        if name in entries:
            continue
        entries[name] = {
            "size": int(size),
            "last_modified": mtime,
            "url": url,
        }
    return entries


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


def download(remote, dest, user_agent):
    """Stream one file to dest/name atomically; verify its byte size."""
    name, url, expected = remote["name"], remote["url"], remote["size"]
    final_path = os.path.join(dest, name)
    tmp_path = final_path + ".part"
    last_exc = None
    for attempt in range(len(RETRY_DELAYS) + 1):
        if attempt:
            time.sleep(RETRY_DELAYS[attempt - 1])
        try:
            req = urllib.request.Request(url, headers={"User-Agent": user_agent})
            with urllib.request.urlopen(req, timeout=CONNECT_TIMEOUT) as resp, \
                    open(tmp_path, "wb") as fh:
                downloaded = 0
                while True:
                    chunk = resp.read(CHUNK)
                    if not chunk:
                        break
                    fh.write(chunk)
                    downloaded += len(chunk)
            if expected is not None and downloaded != expected:
                raise SyncError(
                    f"size mismatch for {name}: index said {expected}, got {downloaded}"
                )
            os.replace(tmp_path, final_path)  # atomic: no half-written files
            return
        except urllib.error.HTTPError as exc:
            if exc.code == 403:
                raise SyncError(
                    f"HTTP 403 for {url}: BLS rejected the User-Agent. "
                    "Set --user-agent to 'YourName your.email@example.com'."
                ) from exc
            last_exc = exc
        except (urllib.error.URLError, OSError) as exc:
            last_exc = exc
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
    raise SyncError(f"download {name} failed after retries: {last_exc}")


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

    added, updated, unchanged, deleted, failed = [], [], [], [], []

    # Deletions: files previously synced by this script but no longer listed.
    for name in sorted(set(manifest) - set(entries)):
        path = os.path.join(dest, name)
        try:
            if os.path.exists(path):
                os.remove(path)
                print(f"deleted {name} (removed upstream)")
            else:
                print(f"deleted {name} (already absent locally)")
            del manifest[name]
            deleted.append(name)
        except OSError as exc:
            failed.append((name, str(exc)))
            print(f"FAILED to delete {name}: {exc}", file=sys.stderr)

    # Additions and updates, decided by manifest size/mtime comparison.
    to_download = []
    for name, meta in sorted(entries.items()):
        known = manifest.get(name)
        if known and known.get("size") == meta["size"] and known.get("last_modified") == meta["last_modified"]:
            unchanged.append(name)
            continue
        state = "unchanged(skip)" if known else "new"
        if known:
            updated.append(name)
            state = "updated"
        else:
            added.append(name)
        print(f"queued {name}: {state}")
        to_download.append({"name": name, **meta})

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
    args = parser.parse_args(argv)

    if not args.url.endswith("/"):
        args.url += "/"
    try:
        sync(args.url, args.dest, args.user_agent, list_only=args.list_only)
    except SyncError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
