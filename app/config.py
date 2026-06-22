from pathlib import Path

APP_NAME = "Riksu Lounas"
TIMEZONE = "Europe/Helsinki"
CACHE_FILE = Path(__file__).resolve().parent / "data" / "lunch_cache.json"
REQUEST_TIMEOUT_SECONDS = 12
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
DAILY_REFRESH_HOUR = 6
DAILY_REFRESH_MINUTE = 0
