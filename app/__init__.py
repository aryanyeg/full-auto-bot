from aiogram import Bot, Dispatcher
from aiogram.client.session.middlewares.request_logging import RequestLogging
from app.middlewares import DbSessionMiddleware

def register_middlewares(bot: Bot,dp: Dispatcher):
    bot.session.middleware(RequestLogging())
    dp.message.middleware(DbSessionMiddleware())
    dp.callback_query.middleware(DbSessionMiddleware())
