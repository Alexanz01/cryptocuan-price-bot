# Cryptocuan Price Bot 🤖💰

A free, open-source Telegram bot for crypto prices and price alerts.

No sign-up, no API key, no paid plan — prices come from the free public
[CoinGecko API](https://www.coingecko.com/en/api). Built for crypto
communities that want quick price checks without opening an exchange app.

## Features

- **/price** — current price + 24h change for any coin (`/price btc`)
- **/top** — top coins by market cap (`/top 5`)
- **/alert** — one-shot price alert, the bot messages you once when the
  target is crossed (`/alert btc 50000`)
- **/alerts** — list your active alerts, **/removealert** — delete one
- Works in groups and private chats; alerts are saved in `alerts.json`,
  so they survive a restart

## Quick start

```bash
git clone https://github.com/alexanz01/cryptocuan-price-bot.git
cd cryptocuan-price-bot
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Get a bot token from [@BotFather](https://t.me/BotFather) on Telegram,
paste it into `.env` as `TELEGRAM_BOT_TOKEN`, then:

```bash
python bot.py
```

## Commands

| Command | What it does |
| --- | --- |
| `/start` | Welcome message |
| `/help` | List of commands |
| `/price <coin>` | Price + 24h change, e.g. `/price eth` |
| `/top [n]` | Top n coins by market cap (default 10, max 20) |
| `/alert <coin> <price>` | Alert once when price crosses target, e.g. `/alert sol 100` |
| `/alerts` | List your active alerts |
| `/removealert <id>` | Delete an alert |

Any coin listed on CoinGecko works — tickers like `btc`, `eth`, `sol`,
`doge`, `pepe` and thousands more.

## How it works

- `bot.py` — Telegram handlers + the alert-checking background job
- `prices.py` — CoinGecko client (price, top coins, ticker lookup) and
  message formatting
- `alerts.py` — alert storage in `alerts.json`, checked every 60 seconds

Tests: `pip install pytest` then `pytest -v`

## Tech

Python 3.10+, [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot),
[aiohttp](https://aiohttp.readthedocs.io/), CoinGecko public API.

## License

MIT — see [LICENSE](LICENSE). Prices are for information only, not
financial advice. DYOR.
