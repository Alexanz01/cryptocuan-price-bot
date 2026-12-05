"""Tests for alerts.py - pure storage logic, no network."""

from alerts import (
    add_alert,
    alerts_for_chat,
    fired_alerts,
    load_alerts,
    remove_alert,
    save_alerts,
)


def test_add_and_list(tmp_path):
    path = tmp_path / "alerts.json"
    alerts = load_alerts(path)
    assert alerts == []
    a1 = add_alert(alerts, 111, "bitcoin", "btc", 50000.0, "above")
    a2 = add_alert(alerts, 222, "ethereum", "eth", 1000.0, "below")
    assert a1["id"] == 1 and a2["id"] == 2
    save_alerts(alerts, path)
    reloaded = load_alerts(path)
    assert len(reloaded) == 2
    assert alerts_for_chat(reloaded, 111) == [a1]
    assert alerts_for_chat(reloaded, 999) == []


def test_remove(tmp_path):
    path = tmp_path / "alerts.json"
    alerts = []
    add_alert(alerts, 111, "bitcoin", "btc", 50000.0, "above")
    assert remove_alert(alerts, 1) is True
    assert alerts == []
    assert remove_alert(alerts, 1) is False


def test_fired_above_and_below():
    alerts = []
    add_alert(alerts, 111, "bitcoin", "btc", 50000.0, "above")
    add_alert(alerts, 111, "ethereum", "eth", 1000.0, "below")
    add_alert(alerts, 111, "solana", "sol", 100.0, "above")
    prices = {
        "bitcoin": {"usd": 51000.0},   # crossed above 50000 -> fires
        "ethereum": {"usd": 1200.0},   # still above 1000 -> waits
        "solana": {"usd": 90.0},       # still below 100 -> waits
    }
    fired, waiting = fired_alerts(alerts, prices)
    assert len(fired) == 1
    assert fired[0][0]["symbol"] == "BTC"
    assert fired[0][1] == 51000.0
    assert len(waiting) == 2


def test_fired_below_target():
    alerts = []
    add_alert(alerts, 111, "ethereum", "eth", 1000.0, "below")
    prices = {"ethereum": {"usd": 999.0}}
    fired, waiting = fired_alerts(alerts, prices)
    assert len(fired) == 1
    assert waiting == []


def test_missing_price_waits():
    alerts = []
    add_alert(alerts, 111, "bitcoin", "btc", 50000.0, "above")
    fired, waiting = fired_alerts(alerts, {})
    assert fired == [] and len(waiting) == 1
