from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo

from app.config import CACHE_FILE, TIMEZONE
from app.models import LunchResponse, LunchResult


LEGACY_FALLBACK_MESSAGE = "Tarkka päivän osio ei löytynyt, näytetään paras automaattinen poiminta lähdesivulta."
NEW_FALLBACK_MESSAGE = "Katso lähde"


def today_key() -> str:
    return datetime.now(ZoneInfo(TIMEZONE)).date().isoformat()


def resolve_date_key(target_date: date | str | None = None) -> str:
    if target_date is None:
        return today_key()
    if isinstance(target_date, date):
        return target_date.isoformat()
    return target_date


class LunchCache:
    def __init__(self, path: Path = CACHE_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _path_for_date(self, date_key: str) -> Path:
        if date_key == today_key():
            return self.path
        return self.path.with_name(f"lunch_cache_{date_key}.json")

    def load(self, target_date: date | str | None = None) -> LunchResponse | None:
        date_key = resolve_date_key(target_date)
        candidate_paths = [self._path_for_date(date_key)]
        if date_key == today_key() and self.path not in candidate_paths:
            candidate_paths.append(self.path)

        for path in candidate_paths:
            if not path.exists():
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                self._normalize_legacy_messages(data)
                response = LunchResponse.model_validate(data)
                if response.date == date_key:
                    return response
            except Exception:
                continue
        return None

    def _normalize_legacy_messages(self, data: dict) -> None:
        """Korvaa vanhaan välimuistiin jääneen pitkän fallback-tekstin lyhyellä tekstillä."""
        for lunch in data.get("lunches", []):
            if lunch.get("message") == LEGACY_FALLBACK_MESSAGE:
                lunch["message"] = NEW_FALLBACK_MESSAGE

    def save(self, response: LunchResponse) -> None:
        payload = response.model_dump(mode="json")
        target_path = self._path_for_date(response.date)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile("w", encoding="utf-8", delete=False, dir=target_path.parent) as tmp:
            json.dump(payload, tmp, ensure_ascii=False, indent=2)
            tmp_path = Path(tmp.name)
        tmp_path.replace(target_path)

    def is_stale(self, target_date: date | str | None = None) -> bool:
        return self.load(target_date) is None

    def empty_response(self, app_name: str, restaurant_names: list[str], target_date: date | None = None) -> LunchResponse:
        now = datetime.now(ZoneInfo(TIMEZONE))
        date_key = resolve_date_key(target_date)
        return LunchResponse(
            app_name=app_name,
            date=date_key,
            updated_at=now,
            lunches=[
                LunchResult(
                    name=name,
                    items=[],
                    status="not_found",
                    message="Katso lähde",
                    updated_at=now,
                )
                for name in restaurant_names
            ],
        )
