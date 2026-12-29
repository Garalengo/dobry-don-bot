"""Entry point — aiogram + aiohttp miniapp."""
import asyncio, logging, os
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, WebAppInfo
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from miniapp import setup_routes

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("main")

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
PORT = int(os.getenv("PORT", "10000"))
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://your-app.onrender.com")


class MemoryMM:
    def __init__(self):
        self.users = {}
        self.settings = {}
        self.topics = {}
        self.user_settings = {}

    def get_user_data(self, uid): return self.users.setdefault(int(uid), {})
    def save_user_data(self, uid, d): self.users[int(uid)] = d
    def peek_user(self, uid): return self.users.get(int(uid))
    def get_setting(self, k, default=None): return self.settings.get(k, default)
    def set_setting(self, k, v): self.settings[k] = v
    def get_user_settings(self, uid): return self.user_settings.setdefault(int(uid), {})
    def save_user_settings(self, uid, s): self.user_settings[int(uid)] = s
    def is_premium(self, uid):
        u = self.users.get(int(uid), {})
        return bool(u.get("premium_until") and float(u["premium_until"]) > 0)
    def is_muted(self, uid):
        u = self.users.get(int(uid), {})
        return bool(u.get("muted_until") and float(u["muted_until"]) > 0)
    def is_banned(self, uid): return bool(self.users.get(int(uid), {}).get("banned"))
    def get_requests_left(self, uid):
        u = self.users.get(int(uid), {})
        used = int(u.get("daily_requests", 0))
        bonus = int(u.get("bonus_requests", 0))
        left = max(0, 10 + bonus - used)
        return (left, bonus, left)
    def check_and_increment_limit(self, uid, amount=1):
        u = self.get_user_data(uid)
        used = int(u.get("daily_requests", 0))
        limit = 10 + int(u.get("bonus_requests", 0))
        if used + amount > limit: return False
        u["daily_requests"] = used + amount
        self.save_user_data(uid, u)
        return True
    def list_moderators(self): return []
    def list_topics(self, uid): return self.topics.get(int(uid), [])
    def get_active_topic(self, uid): return None
    def get_topic_messages(self, uid, tid, limit=60): return []
    def get_topic_history(self, uid, limit=60): return []


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN не установлен")

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    mm = MemoryMM()

    # ⚡ ЗДЕСЬ подключи LLM ⚡
    async def chat_response(uid, text, image_b64=None):
        return f"Эхо: {text}"
    bot.chat_response = chat_response

    @dp.message(CommandStart())
    async def on_start(message: Message):
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(
                text="⚡ Открыть Mini App",
                web_app=WebAppInfo(url=WEBAPP_URL),
            )
        ]])
        await message.answer("Привет! Это Добрый Дон ⚡", reply_markup=kb)

    app = web.Application()
    setup_routes(app, bot, mm)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    log.info(f"Miniapp на порту {PORT}")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
