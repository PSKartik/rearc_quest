"""Parse a download.bls.gov directory index into {filename: {size, mtime, url}}.

Filenames are discovered dynamically here — nothing about the remote file
list is hardcoded anywhere in the package.
"""

import re
from urllib.parse import urljoin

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
