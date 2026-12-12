import asyncio
import hashlib
import os
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

load_dotenv()

TOKEN = os.getenv("TOKEN")
RENDER_URL = os.getenv("RENDER_EXTERNAL_URL")

if not TOKEN:
    raise RuntimeError("Falta la variable de entorno TOKEN.")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    botones = [[InlineKeyboardButton("Regalo 🎁", callback_data="info")]]
    await update.message.reply_text("¡Hola! Presiona el botón para tener una sorpresa", reply_markup=InlineKeyboardMarkup(botones))

async def al_pulsar_boton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Karen es una puta")

async def eco(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(update.message.text)

builder = ApplicationBuilder().token(TOKEN)
if RENDER_URL:
    builder = builder.updater(None)

app = builder.build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(al_pulsar_boton))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, eco))

async def run_render_webhook():
    import uvicorn
    from starlette.applications import Starlette
    from starlette.requests import Request
    from starlette.responses import PlainTextResponse, Response
    from starlette.routing import Route

    port = int(os.environ.get("PORT", 10000))
    secret_token = hashlib.sha256(TOKEN.encode()).hexdigest()[:32]
    webhook_url = f"{RENDER_URL.rstrip('/')}/webhook"

    async def telegram_webhook(request: Request) -> Response:
        if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != secret_token:
            return Response(status_code=403)
        data = await request.json()
        await app.update_queue.put(Update.de_json(data=data, bot=app.bot))
        return Response()

    async def health(_: Request) -> PlainTextResponse:
        return PlainTextResponse("Bot activo")

    starlette_app = Starlette(
        routes=[
            Route("/", health, methods=["GET", "HEAD"]),
            Route("/webhook", telegram_webhook, methods=["POST"]),
        ]
    )

    server = uvicorn.Server(
        uvicorn.Config(
            app=starlette_app,
            host="0.0.0.0",
            port=port,
            use_colors=False,
        )
    )

    async with app:
        await app.bot.set_webhook(url=webhook_url, secret_token=secret_token)
        await app.start()
        await server.serve()
        await app.stop()

if __name__ == "__main__":
    if RENDER_URL:
        asyncio.run(run_render_webhook())
    else:
        app.run_polling()
