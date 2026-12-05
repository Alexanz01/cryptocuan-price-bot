"""Tests for prices.py - formatting (offline) and CoinGecko (live)."""

from prices import new_session
import pytest

from prices import (
    COMMON_COINS,
    format_change,
    format_price_message,
    format_top_message,
    format_usd,
    get_price,
    get_top,
    resolve_symbol,
)


def test_format_usd_big():
    assert format_usd(44928.5) == "$44,928.50"
    assert format_usd(1314.23) == "$1,314.23"


def test_format_usd_small():
    assert format_usd(0.5) == "$0.5"
    assert format_usd(0.00001234) == "$0.00001234"


def test_format_usd_none():
    assert format_usd(None) == "n/a"


def test_format_change():
    assert format_change(2.3456).startswith("📈 +2.35%")
    assert format_change(-1.2).startswith("📉 -1.20%")
    assert format_change(None) == "n/a"


def test_format_price_message():
    msg = format_price_message("btc", "bitcoin", {"usd": 44928.5, "usd_24h_change": -3.25})
    assert "BTC" in msg
    assert "$44,928.50" in msg
    assert "-3.25%" in msg


def test_format_top_message():
    coins = [
        {"symbol": "btc", "current_price": 44928.5, "price_change_percentage_24h": 1.5},
        {"symbol": "eth", "current_price": 2500.0, "price_change_percentage_24h": -2.0},
    ]
    msg = format_top_message(coins)
    assert "1. BTC" in msg and "$44,928.50" in msg
    assert "2. ETH" in msg and "$2,500.00" in msg


def test_common_coins_known():
    assert COMMON_COINS["btc"] == "bitcoin"
    assert COMMON_COINS["eth"] == "ethereum"
    assert COMMON_COINS["sol"] == "solana"


@pytest.mark.asyncio
async def test_resolve_symbol_fast_path():
    async with new_session() as session:
        assert await resolve_symbol(session, "BTC") == "bitcoin"
        assert await resolve_symbol(session, "eth") == "ethereum"
        assert await resolve_symbol(session, "  sol ") == "solana"


@pytest.mark.asyncio
async def test_resolve_symbol_unknown():
    async with new_session() as session:
        assert await resolve_symbol(session, "notacoinzzz") is None


@pytest.mark.asyncio
async def test_live_price_bitcoin():
    async with new_session() as session:
        price = await get_price(session, "bitcoin")
        assert price is not None
        assert price["usd"] > 0
        assert isinstance(price["usd_24h_change"], float)


@pytest.mark.asyncio
async def test_live_top_five():
    async with new_session() as session:
        coins = await get_top(session, 5)
        assert len(coins) == 5
        assert coins[0]["id"] == "bitcoin"  # BTC is #1 by market cap
        assert all(c["current_price"] > 0 for c in coins)
