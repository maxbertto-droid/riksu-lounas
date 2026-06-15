from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo

from app.config import CACHE_FILE, TIMEZONE
from app.models import LunchResponse, LunchResult


LEGACY_FALLBACK_MESSAGE = "Tarkka päivän osio ei löytynyt, näytetään paras automaattinen poiminta lähdesivulta."
NEW_FALLBACK_MESSAGE = "Katso lähde"


def today_key() -> str:
    return datetime.now(ZoneInfo(TIMEZONE)).date().isoformat()


class LunchCache:
    def __init__(self, path: Path = CACHE_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> LunchResponse | None:
        if not self.path.exists():
            return None
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._normalize_legacy_messages(data)
            return LunchResponse.model_validate(data)
        except Exception:
            return None

    def _normalize_legacy_messages(self, data: dict) -> None:
        """Korvaa vanhaan välimuistiin jääneen pitkän fallback-tekstin lyhyellä tekstillä."""
        for lunch in data.get("lunches", []):
            if lunch.get("message") == LEGACY_FALLBACK_MESSAGE:
                lunch["message"] = NEW_FALLBACK_MESSAGE

    def save(self, response: LunchResponse) -> None:
        payload = response.model_dump(mode="json")
        with NamedTemporaryFile("w", encoding="utf-8", delete=False, dir=self.path.parent) as tmp:
            json.dump(payload, tmp, ensure_ascii=False, indent=2)
            tmp_path = Path(tmp.name)
        tmp_path.replace(self.path)

    def is_stale(self) -> bool:
        cached = self.load()
        if cached is None:
            return True
        return cached.date != today_key()

    def empty_response(self, app_name: str, restaurant_names: list[str]) -> LunchResponse:
        now = datetime.now(ZoneInfo(TIMEZONE))
        return LunchResponse(
            app_name=app_name,
            date=now.date().isoformat(),
            updated_at=now,
            lunches=[
                LunchResult(
                    name=name,
                    items=[],
                    status="not_found",
                    message="Lounastietoja ei ole vielä haettu.",
                    updated_at=now,
                )
                for name in restaurant_names
            ],
        )
