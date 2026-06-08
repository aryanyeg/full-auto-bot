import logging

from aiogram import types, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.bot_db.db import async_session_maker
from app.filters import IsAdmin, IsSuperUser
from app.bot_db.models import User
from bot_instance import bot
from .states import SetPanelStates

router = Router()


@router.message(Command('admin_panel'), IsSuperUser(async_session_maker))
async def admin_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.InlineKeyboardButton(text='|🔏|-تنظیم ادمین', callback_data='make_admin')],
        [types.InlineKeyboardButton(text='|🔐|-تنظیم مالک', callback_data='make_owner')],
        [types.InlineKeyboardButton(text='|🔒|-حذف ادمین', callback_data='remove_admin')],
        [types.InlineKeyboardButton(text='|📝|-خبررسانی', callback_data='broadcast')],
        [types.InlineKeyboardButton(text='|👾|- block user', callback_data='block_user')],
        [types.InlineKeyboardButton(text='|⚡️|- remove from blocked', callback_data='remove_blocked')],
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.reply(f"wellcome to panel {message.from_user.username} ", reply_markup=keyboard)
    await state.set_state(SetPanelStates.waiting_for_owner_command)


@router.message(lambda message: message.text == ' پنل ادمین', IsAdmin(async_session_maker))
async def admin_panel(message: types.Message, state: FSMContext):
    buttons = [
        [types.InlineKeyboardButton(text='|🔏|-تنظیم ادمین', callback_data='make_admin')],
        [types.InlineKeyboardButton(text='|🔒|-حذف ادمین', callback_data='remove_admin')],
        [types.InlineKeyboardButton(text='|🔐|-تنظیم مالک', callback_data='make_owner')],
        [types.InlineKeyboardButton(text='|📝|-خبررسانی', callback_data='broadcast')],
        [types.InlineKeyboardButton(text='|👾|- block user', callback_data='block_user')],
        [types.InlineKeyboardButton(text='|⚡️|- remove from blocked', callback_data='remove_blocked')],
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.reply(f"wellcome to panel {message.from_user.username} ", reply_markup=keyboard)
    await state.set_state(SetPanelStates.waiting_for_owner_command)


@router.callback_query(SetPanelStates.waiting_for_owner_command, lambda call: call.data == 'make_owner')
async def set_superuser(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(SetPanelStates.get_name_superuser)
    await callback.answer('please enter user name:')


@router.message(SetPanelStates.get_name_superuser)
async def set_name_superuser(message: types.Message, state: FSMContext):
    await state.update_data(superuser_name=message.text)
    await state.set_state(SetPanelStates.get_id_superuser)
    await message.reply('please enter user telegram id:')


@router.message(SetPanelStates.get_id_superuser)
async def set_superuser_id(message: types.Message, state: FSMContext, session: AsyncSession):
    try:
        tel_id = int(message.text)
        my_data = await state.get_data()
        superuser_name = my_data.get('superuser_name')
        user = await session.execute(select(User).filter(User.telegram_id == tel_id))
        user = user.scalar_one_or_none()
        if user:
            user.is_admin = True
            user.is_superuser = True
            user.name = superuser_name
            await session.commit()
            await message.reply('مالک اضافه شد')
        else:
            user = User(telegram_id=tel_id, is_superuser=True, is_admin=True, name=superuser_name)
            session.add(user)
            await session.commit()
            await message.reply('مالک جدید اضافه شد')
    except ValueError:
        await message.reply('please enter a valid id')
        await state.clear()
    except Exception as e:
        # Handle other exceptions
        print(f"Error: {e}")
        await message.reply('خطایی رخ داد. لطفاً دوباره امتحان کنید')
    finally:
        # Clear the state
        await state.clear()

@router.callback_query(lambda callback: callback.data == 'remove_blocked', IsAdmin(async_session_maker))
async def remove_from_blocked(callback: types.CallbackQuery, state: FSMContext,session: AsyncSession):
    q = await session.execute(select(User.telegram_id).filter(User.is_blocked == True))
    users = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=f'{user}',callback_data=f'unblock:{user}')] for user in users
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text('which one to unblock?', reply_markup=keyboard)

@router.callback_query(lambda callback: callback.data.startswith('unblock'), IsAdmin(async_session_maker))
async def complete_unblocking(callback: types.CallbackQuery, session: AsyncSession):
    telegram_id = callback.data.split(':')[1]
    q = await session.execute(select(User).filter(User.telegram_id == telegram_id))
    user = q.scalar_one_or_none()
    if user:
        user.is_blocked = False
        await session.commit()
        await callback.message.edit_text(f'unblocked {telegram_id}')

@router.callback_query(lambda c: c.data == 'block_user')
async def block_user_from_bot(c: types.CallbackQuery, state: FSMContext):
    await c.message.edit_text('enter user telegram id')
    await state.set_state(SetPanelStates.waiting_for_telegram_id_blocking)

@router.message(SetPanelStates.waiting_for_telegram_id_blocking)
async def get_id_for_blocked_user(message: types.Message, state: FSMContext,session: AsyncSession):
    try:
        telegram_id = int(message.text)
        q = await session.execute(select(User).where(User.telegram_id == telegram_id))
        user = q.scalar_one_or_none()
        if user:
            user.is_blocked = True
        else:
            new_user = User(telegram_id=telegram_id, is_blocked=True)
            session.add(new_user)
        await session.commit()
        await message.reply('user is blocked')
        await state.clear()
    except ValueError:
        await state.clear()
    except Exception as e:
        logging.error(str(e))

@router.callback_query(SetPanelStates.waiting_for_owner_command, lambda callback: callback.data == 'make_admin')
async def set_admin(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(SetPanelStates.get_name_admin)
    await bot.send_message(chat_id=callback.message.chat.id, text='enter admin title')


@router.message(SetPanelStates.get_name_admin)
async def set_name_admin(message: types.Message, state: FSMContext):
    await state.update_data(admin_name=message.text)
    await state.set_state(SetPanelStates.get_id_admin)
    await message.reply('please enter admin telegram id: ')


@router.message(SetPanelStates.get_id_admin)
async def set_id_admin(message: types.Message, state: FSMContext, session: AsyncSession):
    try:
        tel_id = int(message.text)
        my_data = await state.get_data()
        admin_name = my_data.get('admin_name')

        user = await session.execute(select(User).filter(User.telegram_id == tel_id))
        user = user.scalar_one_or_none()
        if user:
            user.is_admin = True
            user.is_active = True
            user.name = admin_name
            await session.commit()
            await message.reply('ادمین اضافه شد')
        else:
            user = User(telegram_id=tel_id, is_admin=True, name=admin_name,is_active=True)
            session.add(user)
            await session.commit()
            await message.reply('ادمین اضافه شد')
    except ValueError:
        await message.reply('please enter a valid id')
        await state.clear()
    except Exception as e:
        # Handle other exceptions
        await message.reply('خطایی رخ داد. لطفاً دوباره امتحان کنید')
    finally:
        # Clear the state
        await state.clear()


@router.callback_query(SetPanelStates.waiting_for_owner_command, lambda callback: callback.data == 'remove_admin')
async def remove_admin(callback: types.CallbackQuery, session: AsyncSession):
    try:
        admins = await session.execute(select(User).filter(User.is_admin == True))
        admins = admins.scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=admin.name if admin.name else 'unknown',
                                        callback_data=f'remove_admin:{admin.telegram_id}')] for
            admin in admins]
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback.message.answer('select an admin to remove', reply_markup=keyboard)
    except Exception as e:
        await callback.message.reply('something went wrong')
        print(f'exception: {e}')


@router.callback_query(lambda call: call.data.startswith('remove_admin:'))
async def handle_remove_admin(callback_query: types.CallbackQuery, session: AsyncSession):
    try:
        tel_id = callback_query.data.split(":")[1]
        res = await session.execute(select(User).filter(User.telegram_id == tel_id))
        user = res.scalar_one_or_none()
        if user:
            user.is_admin = False
            user.is_superuser = False
            await session.commit()
            await callback_query.answer('Processing removal...')
            await callback_query.message.answer(f'Admin with ID {tel_id} has been removed.')
        else:
            await callback_query.answer('hehehe')
    except Exception as e:
        print(f'remove admin didn"t work {e}')


@router.callback_query(SetPanelStates.waiting_for_owner_command, lambda callback: callback.data == 'broadcast')
async def broadcast_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer(text=f'|⁉️|-now enter your message for')
    await state.set_state(SetPanelStates.waiting_for_broadcast_message)


@router.message(SetPanelStates.waiting_for_broadcast_message)
async def message_broadcast(message: types.Message, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(User))
    users = q.scalars().all()
    for user in users:
        try:
            await bot.send_message(chat_id=int(user.telegram_id), text=message.text)
        except AttributeError:
            pass
        except Exception as e:
            logging.info(f'|⁉️|-failed to send message to {user.telegram_id} with error message {e}')
    await state.clear()
    await message.answer('|⁉️|-خبررسانی انحام شد')
    await admin_panel(message=message, state=state)


@router.callback_query(lambda callback: callback.data.startswith('active_user'), IsAdmin(async_session_maker))
async def active_user(callback: types.CallbackQuery, session: AsyncSession):
    print('active user')
    try:
        user_tel_id = callback.data.split(":")[1]
        q = await session.execute(select(User).filter(User.telegram_id == user_tel_id))
        user = q.scalar_one_or_none()
        user.is_active = True
        await session.commit()
        await bot.send_message(chat_id=int(user_tel_id), text='bot is active for you now')
        await callback.message.edit_text(f'bot activated for {user.telegram_id}')
    except Exception as e:
        logging.error(str(e))


@router.callback_query(lambda callback: callback.data.startswith('cancel_activation'), IsAdmin(async_session_maker))
async def cancel_activation(callback: types.CallbackQuery, session: AsyncSession):
    try:
        user_tel_id = callback.data.split(":")[1]
        q = await session.execute(select(User).filter(User.telegram_id == user_tel_id))
        user = q.scalar_one_or_none()
        user.is_blocked = True
        await session.commit()
        await callback.message.edit_text(f'user blocked from bot {user_tel_id}')
    except Exception as e:
        logging.error(str(e))
