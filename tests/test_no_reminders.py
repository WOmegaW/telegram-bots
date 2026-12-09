"""Решение владельца (09.12.2026): напоминаний «скидка/списать» и утреннего плана в группе нет —
всё смотрят в приложении. Сообщения о действиях сотрудников и резервные копии остаются."""
import dataclasses

import pytest

import flask_app
from conftest import CHAT, add_product


@pytest.fixture
def off(monkeypatch):
    n = flask_app.notifier
    monkeypatch.setattr(n, "cfg", dataclasses.replace(n.cfg, group_reminders=False))


def sent_to_group(tg):
    return [(n, m) for n, m in tg.calls if n.startswith("Send") and getattr(m, "chat_id", None) == CHAT]


def test_default_is_off(monkeypatch):
    from bot.config import load_config
    monkeypatch.delenv("GROUP_REMINDERS")
    assert load_config().group_reminders is False


def test_no_reminders_and_no_plan(client, auth, chat, tg, off, monkeypatch):
    p = add_product(client, auth, name="Йогурт", expiry_days=0)          # срок сегодня
    add_product(client, auth, barcode="4600000000002", name="Хлеб", expiry_days=1)
    # при добавлении — только карточка «добавил(а)», без напоминания «списать»
    photos = [m for n, m in sent_to_group(tg) if n == "SendPhoto"]
    assert len(photos) == 2 and not any("СПИСАТЬ" in (m.caption or "") or "СКИДКУ" in (m.caption or "")
                                        for m in photos)
    tg.calls.clear()
    from test_notifier import at
    at(monkeypatch, 9)
    monkeypatch.setenv("DEPLOY_SECRET", "s3cret-value-123456")
    r = client.post("/__daily", headers={"X-Deploy-Secret": "s3cret-value-123456"})
    assert r.status_code == 200 and r.get_json()["plan_sent_to"] == 0
    r.close()
    assert sent_to_group(tg) == []
    chat.message("/check")
    assert "выключены" in tg.texts()[-1] and not any(n == "SendPhoto" for n, _ in tg.calls)
    # а действия сотрудников по-прежнему видны в группе
    tg.calls.clear()
    client.post(f"/api/products/{p['id']}/writeoff", headers=auth)
    assert any("спис" in (m.text or "").lower() for n, m in sent_to_group(tg) if n == "SendMessage")


def test_backup_still_sent(client, auth, chat, tg, off):
    add_product(client, auth)
    chat.message("/backup_here", private=True)
    assert "SendDocument" in tg.names()
