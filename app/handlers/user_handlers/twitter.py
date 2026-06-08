import logging
from aiogram import types
from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.bot_db.models import User, Settings
from bot_instance import bot
from services.my_services import rate_limit

router = Router()
from app.filters import IsBlocked, IsAdmin
from app.bot_db.db import async_session_maker
from .states import TwitterStates, PlayerPanelStates


async def user_exist(tel_id: int, session: AsyncSession) -> bool:
    user = await session.execute(select(User).filter(User.telegram_id == tel_id))
    return user.scalar_one_or_none() is not None


# @router.callback_query(lambda callback: callback.data == 'send_twitt',
#                        IsBlocked(async_session_maker=async_session_maker, invert=True),PlayerPanelStates.enter_twitter_panel)
# @rate_limit(max_requests=15, time_window=3600)
# async def start_bot_twitt(message: types.Message, state: FSMContext):
#     try:
#         await message.reply('[🕊]-به توییتر خوش آمدید، جهت شروع توییت خود را ارسال کنید.')
#         await state.update_data(username=message.from_user.username, name=message.from_user.first_name,
#                                 user_id=message.from_user.id)
#         await state.set_state(TwitterStates.send_twitt_state)
#     except Exception as err:
#         logging.error(err)


@router.message(TwitterStates.send_twitt_state)
async def get_twitt_ask_for_title(message: types.Message, state: FSMContext):
    if message.content_type == types.ContentType.TEXT:
        simple_message = True
    else:
        simple_message = False
    await state.update_data(message=message, simple_message=simple_message)
    data = await state.get_data()
    twitt_message: types.Message = message
    title = data['castle_name']
    await state.update_data(title=title)
    caption_markup = f'📜-{twitt_message.caption}' if twitt_message.caption else ''
    if twitt_message.content_type == types.ContentType.TEXT:
        sending_twitt = await message.answer(f"""
        |🕊|-توییت جدید از طرف {title}

        📜-{twitt_message.text if twitt_message.text else ''}""")
    elif twitt_message.content_type == types.ContentType.PHOTO:
        sending_twitt = await message.answer_photo(photo=twitt_message.photo[-1].file_id, caption=f"""
        |🕊|-توییت جدید از طرف {title}

        {caption_markup}""")
    elif twitt_message.content_type == types.ContentType.VIDEO:
        sending_twitt = await message.answer_video(video=twitt_message.video.file_id, caption=f"""
        |🕊|-توییت جدید از طرف {title}

        {caption_markup}""")
    elif twitt_message.content_type == types.ContentType.AUDIO:
        sending_twitt = await message.answer_audio(audio=twitt_message.audio.file_id, caption=f"""
        |🕊|-توییت جدید از طرف {title}

        {caption_markup}""")
    elif twitt_message.content_type == types.ContentType.DOCUMENT:
        sending_twitt = await message.answer_document(document=twitt_message.document.file_id, caption=f"""
        |🕊|-توییت جدید از طرف {title}

        {caption_markup}""")
    elif twitt_message.content_type == types.ContentType.VOICE:
        sending_twitt = await message.answer_voice(voice=twitt_message.voice.file_id, caption=f"""
        |🕊|-توییت جدید از طرف {title}

        {caption_markup}""")
    elif twitt_message.content_type == types.ContentType.STICKER:
        await message.reply('[🚫]-مجاز به ارسال استیکر نیستید.')
        await state.clear()
        return
    elif twitt_message.content_type == types.ContentType.VIDEO_NOTE:
        sending_twitt = await message.answer_video_note(video_note=twitt_message.video_note.file_id)
    elif twitt_message.content_type == types.ContentType.ANIMATION:
        sending_twitt = await message.answer_animation(animation=twitt_message.animation.file_id, caption=f"""
        |🕊|-توییت جدید از طرف {title}

        {caption_markup}""")
    await state.update_data(sending_twitt=sending_twitt)
    buttons = [
        [types.InlineKeyboardButton(text='✅', callback_data='confirm_my_twitt')],
        [types.InlineKeyboardButton(text='❌', callback_data='cancel_my_twitt')], ]
    await message.answer('ایا این توییت را تایید میکنید؟', reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await state.set_state(TwitterStates.confirm_twitt_state)

@router.callback_query(lambda call: call.data == 'cancel_my_twitt')
async def cancel_my_twitt(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text('|👾|-توییت شما کنسل شد')


@router.callback_query(lambda callback: callback.data == 'confirm_my_twitt')
async def confirm_my_twitt(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    title = data['title']
    sending_twitt: types.Message = data['sending_twitt']
    simple_message = data['simple_message']
    username = data['username']
    name = data['name']
    user_id = int(data['user_id'])
    q = await session.execute(select(Settings).limit(1))
    settings = q.scalar_one_or_none()
    if simple_message:
        await bot.copy_message(chat_id=settings.twitter_channel_id, from_chat_id=sending_twitt.chat.id,
                               message_id=sending_twitt.message_id)
        await callback.message.edit_text('|🕊|-توییت شما با موفقیت ارسال شد.')
        bot.send_message(text=f"""
     [✉️]-توییت جدید از طرف {title}

[📜]متن توییت: {sending_twitt.caption}

[👤]-نام ارسال کننده: {name}
[🆔]-ایدی شخص: {username}""",chat_id=settings.logging_channel_id)
    else:
        await callback.message.edit_text('توییت شما برای تایید به ادامین ارسال شد')
        buttons = [
            [types.InlineKeyboardButton(text='[✅]- تایید',
                                        callback_data=f'accept_user_twitt:{sending_twitt.message_id}:{sending_twitt.chat.id}:')],
            [types.InlineKeyboardButton(text='[❌]- لغو',
                                        callback_data=f'dont_accept_user_twitt:{sending_twitt.message_id}:{sending_twitt.chat.id}')],
        ]
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await bot.copy_message(chat_id=settings.logging_channel_id, from_chat_id=sending_twitt.chat.id,
                               message_id=sending_twitt.message_id, caption=f"""
     [✉️]-توییت جدید از طرف {title}

[📜]متن توییت: {sending_twitt.caption}
id : {user_id}
[👤]-نام ارسال کننده: {name}
[🆔]-ایدی شخص: {username}
آیا تایید میکنید⁉️
        """, reply_markup=keyboard)


@router.callback_query(lambda callback: callback.data.startswith('accept_user_twitt'))
async def perform_user_special_twitt(callback: types.CallbackQuery, state: FSMContext,session: AsyncSession):
    message_id = callback.data.split(':')[1]
    from_chat_id = callback.data.split(':')[2]
    q = await session.execute(select(Settings).limit(1))
    settings = q.scalar_one_or_none()
    try:
        await bot.copy_message(chat_id=settings.twitter_channel_id, from_chat_id=from_chat_id, message_id=message_id)
        await bot.send_message(chat_id=from_chat_id, text='|✅|- توییت شما توسط ادمین تایید شد')
        await callback.message.delete_reply_markup()
        await callback.message.edit_text(f'{callback.message.text} تایید شد. ')
        await state.clear()
    except Exception as error:
        logging.error(error)


@router.callback_query(lambda callback: callback.data.startswith('dont_accept_user_twitt'))
async def cancel_user_special_twitt(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
