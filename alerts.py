"""One-shot price alerts, persisted in a small JSON file.

An alert fires once - when the price crosses its target - and is then
removed. Alerts are stored per chat so the bot can run in groups too.
"""

import json
from pathlib import Path

DEFAULT_PATH = Path(__file__).with_name("alerts.json")


def load_alerts(path=DEFAULT_PATH):
    """Return the alert list; an empty list when the file is missing."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_alerts(alerts, path=DEFAULT_PATH):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(alerts, f, indent=2)


def add_alert(alerts, chat_id, coin_id, symbol, target, direction):
    """Append an alert and return it (with its new id)."""
    next_id = max((a["id"] for a in alerts), default=0) + 1
    alert = {
        "id": next_id,
        "chat_id": chat_id,
        "coin_id": coin_id,
        "symbol": symbol.upper(),
        "target": target,
        "direction": direction,  # "above" or "below"
    }
    alerts.append(alert)
    return alert


def remove_alert(alerts, alert_id):
    """Remove an alert by id. Returns True if one was removed."""
    before = len(alerts)
    alerts[:] = [a for a in alerts if a["id"] != alert_id]
    return len(alerts) < before


def alerts_for_chat(alerts, chat_id):
    return [a for a in alerts if a["chat_id"] == chat_id]


def fired_alerts(alerts, prices):
    """Split alerts into (fired, still_waiting) given {coin_id: price}."""
    fired, waiting = [], []
    for alert in alerts:
        price = prices.get(alert["coin_id"])
        if price is None:
            waiting.append(alert)
            continue
        current = price.get("usd")
        if current is None:
            waiting.append(alert)
            continue
        if alert["direction"] == "above" and current >= alert["target"]:
            fired.append((alert, current))
        elif alert["direction"] == "below" and current <= alert["target"]:
            fired.append((alert, current))
        else:
            waiting.append(alert)
    return fired, waiting
