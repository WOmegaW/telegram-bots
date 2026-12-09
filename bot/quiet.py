"""Тихие часы: ночью (по умолчанию 21:00–09:00 по Мадриду) всё, что бот пишет в группы,
приходит БЕЗ ЗВУКА — сообщение видно, но телефон не звенит и никого не будит."""
from datetime import datetime, time

from aiogram.client.session.middlewares.base import BaseRequestMiddleware

from .config import Config


def is_quiet(t: time, start: time, end: time) -> bool:
    """Попадает ли время в тихие часы (интервал может переходить через полночь)."""
    if start == end:
        return False                      # тихие часы выключены
    if start < end:
        return start <= t < end
    return t >= start or t < end


class QuietHours(BaseRequestMiddleware):
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def now(self) -> datetime:            # в тестах подменяется
        return datetime.now(self.cfg.tz)

    async def __call__(self, make_request, bot, method):
        chat_id = getattr(method, "chat_id", None)
        if (isinstance(chat_id, int) and chat_id < 0                      # группа, не личный чат
                and "disable_notification" in type(method).model_fields
                and is_quiet(self.now().time(), self.cfg.quiet_from, self.cfg.quiet_to)):
            method.disable_notification = True
        return await make_request(bot, method)


def install(session, cfg: Config) -> QuietHours:
    mw = QuietHours(cfg)
    session.middleware(mw)
    return mw
