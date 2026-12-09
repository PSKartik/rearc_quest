"""Fetch and store the raw US population payload.

Primary source is the Data USA tesseract API (per its current docs); on
failure it falls back to the World Bank indicators API and records which
source produced the payload in _population_meta.json.
"""

import datetime
import hashlib
import json
import os
import sys

from constants import (
    POPULATION_DATAUSA_URL,
    POPULATION_FILE,
    POPULATION_META_FILE,
    POPULATION_WORLDBANK_URL,
)
from errors import SyncError
from http_client import http_get_bytes


def fetch_population(user_agent):
    """Fetch the raw population payload.

    Returns (source_name, url, raw_bytes). Tries the Data USA tesseract
    API first (per its docs); on failure falls back to the World Bank
    indicators API. The payload is returned exactly as served.
    """
    sources = [
        ("datausa", POPULATION_DATAUSA_URL),
        ("worldbank", POPULATION_WORLDBANK_URL),
    ]
    errors = []
    for source_name, url in sources:
        try:
            body = http_get_bytes(url, user_agent)
            json.loads(body)  # sanity: must be valid JSON
            return source_name, url, body
        except (SyncError, json.JSONDecodeError) as exc:
            errors.append(f"{source_name}: {exc}")
            print(f"population source '{source_name}' unavailable: {exc}", file=sys.stderr)
    raise SyncError("all population API sources failed: " + "; ".join(errors))


def sync_population(dest, user_agent):
    """Fetch the population API payload and store it raw in the volume.

    The payload is written verbatim (unmodified) to population_raw.json;
    _population_meta.json records which source/URL produced it and a sha256,
    so unchanged payloads are not re-written (idempotent runs).
    """
    os.makedirs(dest, exist_ok=True)
    source_name, url, body = fetch_population(user_agent)
    digest = hashlib.sha256(body).hexdigest()

    meta_path = os.path.join(dest, POPULATION_META_FILE)
    existing = {}
    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as fh:
                existing = json.load(fh)
        except (OSError, json.JSONDecodeError):
            existing = {}

    if existing.get("sha256") == digest:
        print(f"population: payload unchanged from source '{source_name}' "
              f"(sha256 {digest[:12]}...) -- skipping rewrite")
        return

    final_path = os.path.join(dest, POPULATION_FILE)
    tmp_path = final_path + ".part"
    with open(tmp_path, "wb") as fh:
        fh.write(body)
    os.replace(tmp_path, final_path)  # atomic: no half-written payloads

    meta = {
        "source": source_name,
        "url": url,
        "fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sha256": digest,
        "bytes": len(body),
    }
    tmp_meta = os.path.join(dest, POPULATION_META_FILE + ".tmp")
    with open(tmp_meta, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, sort_keys=True)
    os.replace(tmp_meta, meta_path)

    print(f"population: wrote {len(body)} bytes of raw JSON from '{source_name}' "
          f"to {POPULATION_FILE} (sha256 {digest[:12]}...)")
