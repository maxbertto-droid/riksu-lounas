from pathlib import Path

APP_NAME = "Riksu Lounas"
TIMEZONE = "Europe/Helsinki"
CACHE_FILE = Path(__file__).resolve().parent / "data" / "lunch_cache.json"
REQUEST_TIMEOUT_SECONDS = 12
USER_AGENT = "RiksuLounasBot/1.0 (+https://example.com; lunch menu aggregator)"
DAILY_REFRESH_HOUR = 6
DAILY_REFRESH_MINUTE = 0
