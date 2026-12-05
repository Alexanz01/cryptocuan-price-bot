"""CoinGecko client for Cryptocuan Price Bot.

Uses only the free public CoinGecko API - no API key needed.
All network calls are async (aiohttp) with a short timeout so a slow
API never blocks the bot.
"""

import time

import aiohttp

COINGECKO_API = "https://api.coingecko.com/api/v3"
REQUEST_TIMEOUT = 10  # seconds
COIN_LIST_TTL = 3600  # refresh the coin list at most once an hour


def new_session():
    """HTTP session that honours proxy env vars (needed on some hosts)."""
    return aiohttp.ClientSession(trust_env=True)

# Fast path for the coins people ask about most. The full list lookup
# below is the fallback, so any other coin still works.
COMMON_COINS = {
    "btc": "bitcoin",
    "eth": "ethereum",
    "sol": "solana",
    "usdt": "tether",
    "usdc": "usd-coin",
    "bnb": "binancecoin",
    "xrp": "ripple",
    "doge": "dogecoin",
    "ada": "cardano",
    "trx": "tron",
    "link": "chainlink",
    "avax": "avalanche-2",
    "dot": "polkadot",
    "ltc": "litecoin",
    "shib": "shiba-inu",
    "ton": "the-open-network",
    "matic": "matic-network",
    "atom": "cosmos",
    "near": "near",
    "apt": "aptos",
    "arb": "arbitrum",
    "op": "optimism",
    "pepe": "pepe",
}

_coin_list_cache = {"fetched_at": 0.0, "by_symbol": {}}


async def _fetch_json(session, url, params=None):
    async with session.get(url, params=params, timeout=REQUEST_TIMEOUT) as resp:
        resp.raise_for_status()
        return await resp.json()


async def get_coin_list(session):
    """Return {symbol: coin_id} for every coin on CoinGecko (cached 1h)."""
    now = time.time()
    if now - _coin_list_cache["fetched_at"] < COIN_LIST_TTL and _coin_list_cache["by_symbol"]:
        return _coin_list_cache["by_symbol"]
    data = await _fetch_json(session, f"{COINGECKO_API}/coins/list")
    by_symbol = {}
    for coin in data:
        symbol = coin["symbol"].lower()
        # First entry wins; the COMMON_COINS map handles the big names.
        by_symbol.setdefault(symbol, coin["id"])
    _coin_list_cache["fetched_at"] = now
    _coin_list_cache["by_symbol"] = by_symbol
    return by_symbol


async def resolve_symbol(session, symbol):
    """Turn a ticker like 'btc' into a CoinGecko coin id, or None."""
    symbol = symbol.strip().lower()
    if not symbol:
        return None
    if symbol in COMMON_COINS:
        return COMMON_COINS[symbol]
    by_symbol = await get_coin_list(session)
    return by_symbol.get(symbol)


async def get_price(session, coin_id):
    """Return {'usd': float, 'usd_24h_change': float} or None."""
    data = await _fetch_json(
        session,
        f"{COINGECKO_API}/simple/price",
        params={
            "ids": coin_id,
            "vs_currencies": "usd",
            "include_24hr_change": "true",
        },
    )
    return data.get(coin_id)


async def get_prices(session, coin_ids):
    """Batch price lookup for several coins. Returns {coin_id: {...}}."""
    if not coin_ids:
        return {}
    return await _fetch_json(
        session,
        f"{COINGECKO_API}/simple/price",
        params={
            "ids": ",".join(sorted(set(coin_ids))),
            "vs_currencies": "usd",
            "include_24hr_change": "true",
        },
    )


async def get_top(session, limit=10):
    """Top coins by market cap. Returns a list of market dicts."""
    return await _fetch_json(
        session,
        f"{COINGECKO_API}/coins/markets",
        params={
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": max(1, min(limit, 50)),
            "page": 1,
            "price_change_percentage": "24h",
        },
    )


def format_usd(value):
    """$44,928.50 style formatting; small prices keep more decimals."""
    if value is None:
        return "n/a"
    if value >= 1000:
        return f"${value:,.2f}"
    if value >= 1:
        return f"${value:,.4f}"
    return f"${value:,.8f}".rstrip("0").rstrip(".")


def format_change(change):
    """+2.34% / -1.20% with an arrow, or 'n/a'."""
    if change is None:
        return "n/a"
    arrow = "📈" if change >= 0 else "📉"
    return f"{arrow} {change:+.2f}%"


def format_price_message(symbol, coin_id, price):
    """One-coin price reply for /price."""
    usd = price.get("usd") if price else None
    change = price.get("usd_24h_change") if price else None
    return (
        f"💰 {symbol.upper()} ({coin_id})\n"
        f"Price: {format_usd(usd)}\n"
        f"24h: {format_change(change)}"
    )


def format_top_message(coins):
    """Numbered top-N list for /top."""
    lines = ["🏆 Top Crypto by Market Cap\n"]
    for i, coin in enumerate(coins, start=1):
        symbol = coin["symbol"].upper()
        price = format_usd(coin.get("current_price"))
        change = coin.get("price_change_percentage_24h")
        change_text = f"{change:+.2f}%" if change is not None else "n/a"
        lines.append(f"{i}. {symbol} — {price} ({change_text})")
    return "\n".join(lines)
