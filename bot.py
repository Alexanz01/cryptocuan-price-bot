"""Cryptocuan Price Bot - free crypto prices and price alerts on Telegram.

Commands:
    /start          welcome message
    /help           list of commands
    /price <coin>   current price + 24h change, e.g. /price btc
    /top [n]        top n coins by market cap (default 10)
    /alert <coin> <usd price>   notify once when the price crosses the target
    /alerts         list your active alerts
    /removealert <id>           delete an alert

Setup: copy .env.example to .env, put your bot token from @BotFather in it,
then run: python bot.py
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from alerts import (
    DEFAULT_PATH as ALERTS_PATH,
)
from alerts import (
    add_alert,
    alerts_for_chat,
    fired_alerts,
    load_alerts,
    remove_alert,
    save_alerts,
)
from prices import (
    format_price_message,
    format_top_message,
    format_usd,
    get_price,
    get_prices,
    get_top,
    new_session,
    resolve_symbol,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

CHECK_INTERVAL = 60  # seconds between alert checks
HELP_TEXT = (
    "🤖 Cryptocuan Price Bot\n\n"
    "Free crypto prices, no sign-up needed.\n\n"
    "/price <coin> - price + 24h change (e.g. /price btc)\n"
    "/top [n] - top coins by market cap (e.g. /top 5)\n"
    "/alert <coin> <price> - notify once when price crosses target\n"
    "  (e.g. /alert btc 50000)\n"
    "/alerts - list your active alerts\n"
    "/removealert <id> - delete an alert\n\n"
    "Prices from CoinGecko. Not financial advice - DYOR."
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Halo! Gue bot harga kripto gratis.\n\n"
        "Coba /price btc buat liat harga Bitcoin sekarang.\n"
        "Ketik /help buat liat semua perintah."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT)


async def price_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Pake: /price <coin>  (contoh: /price btc)")
        return
    symbol = context.args[0]
    try:
        async with new_session() as session:
            coin_id = await resolve_symbol(session, symbol)
            if not coin_id:
                await update.message.reply_text(f"Coin '{symbol}' nggak ketemu. Coba simbol lain, contoh: btc, eth, sol.")
                return
            price = await get_price(session, coin_id)
    except Exception:
        logger.exception("price lookup failed")
        await update.message.reply_text("Gagal ambil harga, coba lagi bentar lagi.")
        return
    if not price:
        await update.message.reply_text(f"Nggak ada data harga buat {symbol.upper()} saat ini.")
        return
    await update.message.reply_text(format_price_message(symbol, coin_id, price))


async def top_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    limit = 10
    if context.args:
        try:
            limit = int(context.args[0])
        except ValueError:
            await update.message.reply_text("Pake: /top [jumlah]  (contoh: /top 5)")
            return
        limit = max(1, min(limit, 20))
    try:
        async with new_session() as session:
            coins = await get_top(session, limit)
    except Exception:
        logger.exception("top lookup failed")
        await update.message.reply_text("Gagal ambil data, coba lagi bentar lagi.")
        return
    await update.message.reply_text(format_top_message(coins))


async def alert_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2:
        await update.message.reply_text(
            "Pake: /alert <coin> <harga USD>  (contoh: /alert btc 50000)"
        )
        return
    symbol = context.args[0]
    try:
        target = float(context.args[1])
    except ValueError:
        await update.message.reply_text("Harganya harus angka, contoh: /alert btc 50000")
        return
    if target <= 0:
        await update.message.reply_text("Harganya harus lebih dari 0.")
        return
    try:
        async with new_session() as session:
            coin_id = await resolve_symbol(session, symbol)
            if not coin_id:
                await update.message.reply_text(f"Coin '{symbol}' nggak ketemu.")
                return
            price = await get_price(session, coin_id)
    except Exception:
        logger.exception("alert setup failed")
        await update.message.reply_text("Gagal ambil harga, coba lagi bentar lagi.")
        return
    current = price.get("usd") if price else None
    if current is None:
        await update.message.reply_text(f"Nggak ada data harga buat {symbol.upper()} saat ini.")
        return
    direction = "above" if current < target else "below"
    word = "naik ke" if direction == "above" else "turun ke"
    alerts = load_alerts(ALERTS_PATH)
    alert = add_alert(alerts, update.effective_chat.id, coin_id, symbol, target, direction)
    save_alerts(alerts, ALERTS_PATH)
    await update.message.reply_text(
        f"🔔 Alert #{alert['id']} disetel: {symbol.upper()} {word} {format_usd(target)} "
        f"(sekarang {format_usd(current)}).\nGue kabarin sekali pas harganya kesentuh."
    )


async def alerts_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    alerts = alerts_for_chat(load_alerts(ALERTS_PATH), update.effective_chat.id)
    if not alerts:
        await update.message.reply_text("Belum ada alert aktif. Setel pake /alert <coin> <harga>.")
        return
    lines = ["🔔 Alert aktif:\n"]
    for a in alerts:
        word = "≥" if a["direction"] == "above" else "≤"
        lines.append(f"#{a['id']} {a['symbol']} {word} {format_usd(a['target'])}")
    lines.append("\nHapus pake /removealert <id>")
    await update.message.reply_text("\n".join(lines))


async def removealert_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Pake: /removealert <id>  (contoh: /removealert 1)")
        return
    try:
        alert_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID-nya harus angka, contoh: /removealert 1")
        return
    alerts = load_alerts(ALERTS_PATH)
    if remove_alert(alerts, alert_id):
        save_alerts(alerts, ALERTS_PATH)
        await update.message.reply_text(f"Alert #{alert_id} dihapus.")
    else:
        await update.message.reply_text(f"Alert #{alert_id} nggak ketemu.")


async def check_alerts(context: ContextTypes.DEFAULT_TYPE):
    """Background job: fire any alert whose target price was crossed."""
    alerts = load_alerts(ALERTS_PATH)
    if not alerts:
        return
    coin_ids = [a["coin_id"] for a in alerts]
    try:
        async with new_session() as session:
            prices = await get_prices(session, coin_ids)
    except Exception:
        logger.exception("alert check failed")
        return
    fired, waiting = fired_alerts(alerts, prices)
    for alert, current in fired:
        word = "naik ke" if alert["direction"] == "above" else "turun ke"
        try:
            await context.bot.send_message(
                chat_id=alert["chat_id"],
                text=(
                    f"🔔 {alert['symbol']} {word} {format_usd(alert['target'])}!\n"
                    f"Harga sekarang: {format_usd(current)}"
                ),
            )
        except Exception:
            logger.exception("failed to send alert #%s", alert["id"])
    if fired:
        save_alerts(waiting, ALERTS_PATH)


def build_app(token):
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("price", price_command))
    app.add_handler(CommandHandler("top", top_command))
    app.add_handler(CommandHandler("alert", alert_command))
    app.add_handler(CommandHandler("alerts", alerts_command))
    app.add_handler(CommandHandler("removealert", removealert_command))
    app.job_queue.run_repeating(check_alerts, interval=CHECK_INTERVAL, first=10)
    return app


def main():
    load_dotenv(Path(__file__).with_name(".env"))
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN belum disetel. Copy .env.example ke .env "
            "dan isi token dari @BotFather."
        )
    build_app(token).run_polling()


if __name__ == "__main__":
    main()
