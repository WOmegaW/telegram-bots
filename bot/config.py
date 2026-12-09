import hashlib
import os
from dataclasses import dataclass
from datetime import time
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))


@dataclass(frozen=True)
class Config:
    bot_token: str
    allowed_chat_ids: frozenset[int]
    tz: ZoneInfo
    notify_time: time
    discount_days_before: int
    discount_percent: int
    db_path: str
    proxy: str | None
    webhook_secret: str
    webapp_enabled: bool
    owner_ids: frozenset[int]
    quiet_from: time
    quiet_to: time
    group_reminders: bool


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("Не задан BOT_TOKEN (см. .env.example)")

    raw_ids = os.getenv("ALLOWED_CHAT_IDS", "")
    ids = frozenset(int(x) for x in raw_ids.replace(" ", "").split(",") if x)

    db_path = os.getenv("DB_PATH", "data/expiry.db")
    if not os.path.isabs(db_path):
        db_path = os.path.join(ROOT, db_path)
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    hh, mm = os.getenv("NOTIFY_TIME", "09:00").split(":")

    def hhmm(name: str, default: str) -> time:
        h, m = (os.getenv(name, "").strip() or default).split(":")
        return time(int(h), int(m))

    return Config(
        bot_token=token,
        allowed_chat_ids=ids,
        tz=ZoneInfo(os.getenv("STORE_TZ", "Europe/Madrid")),
        notify_time=time(int(hh), int(mm)),
        discount_days_before=int(os.getenv("DISCOUNT_DAYS_BEFORE", "2")),
        discount_percent=int(os.getenv("DISCOUNT_PERCENT", "50")),
        db_path=db_path,
        proxy=os.getenv("PROXY_URL", "").strip() or None,
        webhook_secret=os.getenv("WEBHOOK_SECRET", "").strip()
        or hashlib.sha256(token.encode()).hexdigest()[:32],
        webapp_enabled=os.getenv("WEBAPP", "1").strip() not in {"0", "false", "no", ""},
        owner_ids=frozenset(int(x) for x in os.getenv("BOT_OWNER_IDS", "").replace(" ", "").split(",") if x),
        quiet_from=hhmm("QUIET_FROM", "21:00"),   # с этого времени в группы — без звука
        quiet_to=hhmm("QUIET_TO", "09:00"),       # до этого времени
        # напоминания «скидка/списать» и утренний план в группу. Выключены по решению владельца
        # (09.12.2026): всё смотрят в приложении. Включить: GROUP_REMINDERS=1
        group_reminders=os.getenv("GROUP_REMINDERS", "0").strip() in {"1", "true", "yes"},
    )
