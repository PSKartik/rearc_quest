"""Unit tests for src/ingestion/sync_bls_pr.py — pure logic only, no network.

Covers the index-listing parser and the manifest-diff planner extracted as
plan_sync(), plus the manifest save/load round-trip. HTTP behaviour (403
handling, retries, atomic writes) is exercised by the integration runs
documented in PROCESS.md.

Run from the repo root:
    python -m pytest tests/test_sync_bls_pr.py -v

On a Databricks /Workspace checkout, add "--assert=plain -p no:cacheprovider"
(the mount cannot host __pycache__ dirs; see README).
"""

import os
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TESTS_DIR, "..", "src", "ingestion"))

import sync_bls_pr as mod  # noqa: E402

BASE = "https://download.bls.gov/pub/time.series/pr/"

# Fixture shaped like the real download.bls.gov directory index: mtime,
# clock and size columns precede each <A HREF>; header links, the parent
# directory, an off-site link and a subdirectory link must all be ignored.
INDEX_HTML = """
<html><head><title>Index of /pub/time.series/pr/</title></head><body>
<h1>Index of /pub/time.series/pr/</h1><pre><hr>
<img src="/icons/blank.gif"> <a href="?C=N;O=A">Name</a> <a href="?C=M;O=A">mtime</a>
<hr> <img src="/icons/back.gif"> <a href="/pub/time.series/">Parent directory</a>
 12/8/2026  8:30 AM     1024 <A HREF="/pub/time.series/pr/pr.class">pr.class</A>
<br>11/1/2026  6:02 AM   735490 <A HREF="/pub/time.series/pr/pr.data.0.Current">pr.data.0.Current</A>
<br>12/8/2026  8:30 AM      399 <A HREF="https://download.bls.gov/pub/time.series/pr/pr.measure">pr.measure</A>
<br>10/3/2026 11:00 AM      777 <A HREF="https://example.com/evil.exe">evil.exe</A>
<br> 9/9/2026  9:00 AM      555 <A HREF="/pub/time.series/pr/subdir/">subdir/</A>
</pre><hr></body></html>
"""


def test_parse_listing_extracts_flat_files():
    entries = mod.parse_listing(INDEX_HTML, BASE)
    assert set(entries) == {"pr.class", "pr.data.0.Current", "pr.measure"}
    assert entries["pr.class"]["size"] == 1024
    assert entries["pr.class"]["last_modified"] == "12/8/2026"
    # absolute-URL hrefs still resolve under the base and keep a flat name
    assert entries["pr.measure"]["url"] == BASE + "pr.measure"


def test_parse_listing_ignores_directories_and_offsite_links():
    entries = mod.parse_listing(INDEX_HTML, BASE)
    assert "evil.exe" not in entries       # off-site host
    assert "subdir" not in entries         # directory link (trailing slash)
    assert all("/" not in name for name in entries)  # flat files only


def test_plan_sync_classifies_all_four_states():
    entries = {
        "kept.txt": {"size": 10, "last_modified": "1/1/2026", "url": BASE + "kept.txt"},
        "changed.txt": {"size": 20, "last_modified": "1/2/2026", "url": BASE + "changed.txt"},
        "brand-new.txt": {"size": 5, "last_modified": "1/3/2026", "url": BASE + "brand-new.txt"},
    }
    manifest = {
        "kept.txt": {"size": 10, "last_modified": "1/1/2026"},
        "changed.txt": {"size": 15, "last_modified": "1/1/2026"},
        "gone.txt": {"size": 99, "last_modified": "1/1/2026"},
    }
    plan = mod.plan_sync(entries, manifest)
    assert plan["unchanged"] == ["kept.txt"]
    assert plan["updated"] == ["changed.txt"]
    assert plan["added"] == ["brand-new.txt"]
    assert plan["deleted"] == ["gone.txt"]
    # download queue contains exactly the new + updated files, sorted
    assert [r["name"] for r in plan["to_download"]] == ["brand-new.txt", "changed.txt"]


def test_plan_sync_flags_mtime_only_change_as_update():
    entries = {"f": {"size": 10, "last_modified": "2/2/2026", "url": "u"}}
    manifest = {"f": {"size": 10, "last_modified": "1/1/2026"}}
    plan = mod.plan_sync(entries, manifest)
    assert plan["updated"] == ["f"]
    assert plan["unchanged"] == []


def test_plan_sync_empty_manifest_means_everything_added():
    entries = {"a": {"size": 1, "last_modified": "x", "url": "u"},
               "b": {"size": 2, "last_modified": "y", "url": "u"}}
    plan = mod.plan_sync(entries, {})
    assert plan["added"] == ["a", "b"]
    assert plan["deleted"] == [] and plan["unchanged"] == [] and plan["updated"] == []


def test_manifest_roundtrip_is_atomic_and_lossless():
    with tempfile.TemporaryDirectory() as tmp:
        manifest = {"a.txt": {"size": 1, "last_modified": "1/1/2026"}}
        mod.save_manifest(tmp, manifest)
        assert mod.load_manifest(tmp) == manifest
        # the .tmp staging file must not linger after the atomic replace
        assert not os.path.exists(os.path.join(tmp, mod.MANIFEST_NAME + ".tmp"))
