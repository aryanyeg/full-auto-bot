import logging

from aiogram import Router,types
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot_db.models import User
from app.handlers.user_handlers.states import UserStates
from bot_instance import bot
from services.my_services import get_user

router = Router()

@router.message(Command('id'))
async def id_command(message: types.Message):
    if message.chat.type in ['group', 'supergroup','channel']:
        await message.reply(f'{message.chat.id}')

@router.message(Command('channel_id'))
async def channel_id_command(message: types.Message,state: FSMContext):
    await message.reply('.یوزر نیم چنل خود را بدون @ اول ان ارسال کنید  توجه داشته باشید که ربات از قبل باید در ان چنل عضو باشد')
    await state.set_state(UserStates.get_channel_username)

@router.message(UserStates.get_channel_username)
async def return_channel_id_command(message: types.Message,state: FSMContext):
    username = message.text
    try:
        # Fetch the chat object by username
        chat = await bot.get_chat(f"@{username}")
        await message.reply(f'{chat.id}')
    except:
        await state.clear()


@router.message(CommandStart())
async def on_start(message: types.Message,session:AsyncSession):
    bot_info = await bot.get_me()
    await message.reply(f'welcome to @{bot_info.username} ')
    user = await get_user(session=session,user_telegram_id=message.from_user.id)
    if not user:
        new_user = User(telegram_id=message.from_user.id)
        session.add(new_user)
        await session.commit()
        logging.log(msg=f'new user added {message.from_user.id}',level=1)



