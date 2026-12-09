"""HTTP plumbing: small GETs with retries, and atomic streaming downloads."""

import os
import time
import urllib.error
import urllib.request

from constants import CHUNK, CONNECT_TIMEOUT, RETRY_DELAYS
from errors import SyncError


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
