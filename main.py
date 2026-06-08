import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.types import BotCommand
from config import API_TOKEN
from bot_instance import bot, dp
from app.handlers import register_handlers
from app import register_middlewares
from app.bot_db.db import init_db

logging.basicConfig(level=logging.INFO)

async def set_commands(bot: Bot):
    commands = [
        BotCommand(command='start', description='Start the bot'),
        BotCommand(command='panel', description='admin panel'),
        BotCommand(command='game_panel', description='game admin panel'),
        BotCommand(command='admin_panel', description='admin panel'),
        BotCommand(command='id', description='get chat id'),
    ]
    await bot.set_my_commands(commands)

async def on_startup(dispatcher: Dispatcher):
    register_middlewares(bot, dp=dp)
    register_handlers(dispatcher)
    await set_commands(bot)
    logging.info(f'Bot started')

async def on_shutdown(dispatcher: Dispatcher):
    logging.warning('Shutting down..')
    await dispatcher.storage.close()
    await dispatcher.stop_polling()
    logging.warning('Bye!')

async def main():
    await init_db()
    logging.info('Initializing database..')
    await on_startup(dp)
    # Start polling
    try:
        await dp.start_polling(bot,allowed_updates=['message','callback_query'])
        logging.info('Bot started')
    except KeyboardInterrupt:
        await on_shutdown(dp)

if __name__ == '__main__':
    asyncio.run(main())