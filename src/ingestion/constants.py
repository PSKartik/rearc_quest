"""Shared tunables for the src/ingestion package — one place to change."""

# BLS asks automated clients to identify themselves; a bare default
# User-Agent (e.g. "Python-urllib/3.x") is rejected with HTTP 403.
DEFAULT_USER_AGENT = "Karthik Pandithar karthik.pandithar32@gmail.com"
DEFAULT_URL = "https://download.bls.gov/pub/time.series/pr/"
DEFAULT_DEST = "/Volumes/main/rearc_quest/raw_landing"
MANIFEST_NAME = "_sync_manifest.json"
POPULATION_FILE = "population_raw.json"          # raw JSON payload, as served
POPULATION_META_FILE = "_population_meta.json"   # which source produced it
# Data USA's classic /api/data endpoint is retired; the current documented
# endpoint is the tesseract API (https://datausa.io/about/api/).
POPULATION_DATAUSA_URL = (
    "https://api.datausa.io/tesseract/data.jsonrecords"
    "?cube=acs_yg_total_population_1&measures=Population&drilldowns=Nation,Year"
)
# Documented fallback (no key required):
# https://datahelpdesk.worldbank.org/knowledgebase/articles/898599
POPULATION_WORLDBANK_URL = (
    "https://api.worldbank.org/v2/country/USA/indicator/SP.POP.TOTL"
    "?format=json&per_page=500"
)
CONNECT_TIMEOUT = 30
RETRY_DELAYS = (1, 2, 4)  # seconds, between retry attempts
MAX_WORKERS = 4
CHUNK = 1 << 20  # 1 MiB
