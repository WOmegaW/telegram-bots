"""Тихие часы: ночью сообщения в группу приходят без звука, днём — как обычно."""
import datetime as dt
from datetime import time

import flask_app
from bot.quiet import is_quiet
from conftest import CHAT, QUIET, USER_ID, add_product


def set_hour(hour, minute=0):
    QUIET.now = lambda: dt.datetime.now(flask_app.cfg.tz).replace(hour=hour, minute=minute)


def group_sends(tg):
    return [m for n, m in tg.calls if n.startswith("Send") and getattr(m, "chat_id", None) == CHAT]


def test_is_quiet_over_midnight():
    nine_pm, nine_am = time(21), time(9)
    assert is_quiet(time(21, 0), nine_pm, nine_am) and is_quiet(time(23, 18), nine_pm, nine_am)
    assert is_quiet(time(0, 0), nine_pm, nine_am) and is_quiet(time(8, 59), nine_pm, nine_am)
    assert not is_quiet(time(9, 0), nine_pm, nine_am) and not is_quiet(time(15), nine_pm, nine_am)
    assert not is_quiet(time(20, 59), nine_pm, nine_am)
    assert not is_quiet(time(3), time(0), time(0))            # одинаковое время — выключено


def test_night_messages_to_group_are_silent(client, auth, chat, tg):
    set_hour(23, 18)
    pid = add_product(client, auth, name="Хлеб", expiry_days=1)["id"]     # фото + напоминание в группу
    client.post(f"/api/products/{pid}/sold", headers=auth)                # «Аня отметила продажу»
    chat.message("/soon")                                                 # ответ бота в группе
    sent = group_sends(tg)
    assert len(sent) >= 3 and all(m.disable_notification for m in sent)


def test_day_messages_ring_as_usual(client, auth, chat, tg):
    set_hour(9, 0)
    add_product(client, auth, name="Хлеб", expiry_days=1)
    chat.message("/soon")
    sent = group_sends(tg)
    assert sent and not any(m.disable_notification for m in sent)


def test_private_chat_not_affected(chat, tg):
    set_hour(2)
    chat.message("/help", private=True)
    [m] = [m for n, m in tg.calls if n == "SendMessage" and m.chat_id == USER_ID]
    assert not m.disable_notification
