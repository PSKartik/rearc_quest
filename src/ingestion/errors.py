"""Error type shared across the ingestion package."""


class SyncError(RuntimeError):
    """Actionable sync failure (rejected User-Agent, network, size mismatch)."""
