from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot_db.db import async_session_maker
from app.bot_db.models import Settings
from app.filters import IsAdmin
from app.handlers.game_handlers.game_panel import gm_panel
from app.handlers.game_handlers.states import RobotSettingsStates

router = Router()


@router.message(lambda message: message.text == '|🤖|- مدیریت ربات',IsAdmin(async_session_maker=async_session_maker))
async def robot_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='|🏇🏻|- تنظیم چنل لشکرکشی')],
        [types.KeyboardButton(text='|🕊|- تنظیم چنل توییتر')],
        [types.KeyboardButton(text='|📝|- تنظیم متن خوش امد گویی به ربات')],
        [types.KeyboardButton(text='|🔐|- قفل ربات')],
        [types.KeyboardButton(text='|✍🏼|- تنظیم گپ گزارشات')],
        [types.KeyboardButton(text='|🤖|- مدیریت انواع لشکرکشی و دستور حمله')],
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer('🤖 به پنل ربات خوش امدید, قسمت مدنظر خود را انتخاب کنید. ', reply_markup=reply_markup)
    await state.set_state(RobotSettingsStates.enter_robot_settings)
@router.message(lambda message : message.text == '🔙' , RobotSettingsStates.enter_robot_settings)
async def back_from_robot_panel(message: types.Message, state: FSMContext):
    await gm_panel(message,state)

@router.message(lambda message: message.text == '|🤖|- مدیریت انواع لشکرکشی و دستور حمله')
async def change_on_off_campaign(message: types.Message, state: FSMContext):
    buttons = [
        [types.KeyboardButton(text='لشکرکشی زمینی')],
        [types.KeyboardButton(text='لشکرکشی دریایی')],
        [types.KeyboardButton(text='لشکرکشی هواییی')],
        [types.KeyboardButton(text='لشکرکشی زمینی')],
        [types.KeyboardButton(text='دستورحمله زمینی')],
        [types.KeyboardButton(text='دستورحمله دریایی')],
        [types.KeyboardButton(text='دستورحمله هوایی')],
        [types.KeyboardButton(text='دستورحمله موشکی')],
        [types.KeyboardButton(text='برگشت')]

    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons,resize_keyboard=True, selective=True)
    await message.answer('وضعیت کدام را تغییر میدهید',reply_markup=reply_markup)
    await state.set_state(RobotSettingsStates.change_on_off)

@router.message(RobotSettingsStates.change_on_off)
async def chamge_off_on(message: types.Message, state: FSMContext,session:AsyncSession):
    q = await session.execute(select(Settings).limit(1))
    setting = q.scalar_one()
    match message.text:
        case 'لشکرکشی زمینی':
            msg = 'لشکرکشی زمینی خاموش شد' if setting.is_ground_campaign_on else 'لشکرکشی زمینی روشن شد'
            setting.is_ground_campaign_on = False if setting.is_ground_campaign_on else True
        case 'لشکرکشی دریایی':
            msg = 'لشکرکشی دریایی خاموش شد' if setting.is_see_campaign_on else 'لشکرکشی دریایی روشن شد'
            setting.is_see_campaign_on = False if setting.is_see_campaign_on else True
        case 'لشکرکشی هوایی':
            msg = 'لشکرکشی هوایی خاموش شد' if setting.is_air_campaign_on else 'لشکرکشی هوایی روشن شد'
            setting.is_air_campaign_on = False if setting.is_air_campaign_on else True
        case 'دستورحمله زمینی':
            msg = 'دستورحمله زمینی خاموش شد' if setting.is_ground_attack_on else 'دستورحمله زمینی روشن شد'
            setting.is_ground_attack_on = False if setting.is_ground_attack_on else True
        case 'دستورحمله دریایی':
            msg = 'دستورحمله دریابی خاموش شد' if setting.is_see_attack_on else 'دستورحمله دریایی روشن شد'
            setting.is_see_attack_on = False if setting.is_see_attack_on else True
        case 'دستورحمله هوایی':
            msg = 'دستورحمله هوایی خاموش شد' if setting.is_air_attack_on else 'دستورحمله هوایی روشن شد'
            setting.is_air_attack_on = False if setting.is_air_attack_on else True
        case 'دستورحمله موشکی':
            msg = 'دستورحمله موشکی خاموش شد' if setting.is_rocket_attack_on else 'دستورحمله موشکی روشن شد'
            setting.is_rocket_attack_on = False if setting.is_rocket_attack_on else True
        case _:
            msg = ''
    if msg:
        await message.answer(msg)
    await session.commit()


@router.message(lambda message: message.text == '|📝|- تنظیم متن خوش امد گویی به ربات',RobotSettingsStates.enter_robot_settings)
async def set_start_message_of_bot(message: types.Message, state: FSMContext):
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer('متن خوش امدگویی را وارد کنید.',reply_markup=keyboard)
    await state.set_state(RobotSettingsStates.waiting_for_wellcome_message)

@router.message(RobotSettingsStates.waiting_for_wellcome_message)
async def finish_wellcome_message(message: types.Message, state: FSMContext,session: AsyncSession):
    q = await session.execute(select(Settings))
    setting = q.scalar_one()
    setting.start_message = message.text
    await session.commit()
    await message.answer('با موفقیت ست شد ✅')

@router.message(lambda message: message.text =='|🔐|- قفل ربات',RobotSettingsStates.enter_robot_settings)
async def turn_off_bot(message: types.Message, state: FSMContext,session: AsyncSession):
    q = await session.execute(select(Settings))
    setting = q.scalar_one()
    setting.is_active = not setting.is_active
    await session.commit()
    if setting.is_active:
        await message.answer('ربات فعال شد ✅')
    else:
        await message.answer('🤖 ربات قفل شد'),
    await robot_panel(message, state)

@router.message(lambda message: message.text in ['|🏇🏻|- تنظیم چنل لشکرکشی','|🕊|- تنظیم چنل توییتر','|✍🏼|- تنظیم گپ گزارشات'], RobotSettingsStates.enter_robot_settings)
async def change_campaign_channel(message: types.Message, state: FSMContext):
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    match message.text:
        case '|🏇🏻|- تنظیم چنل لشکرکشی':
            robot_change = 'لشکرکشی'
        case '|🕊|- تنظیم چنل توییتر':
            robot_change = 'توییتر'
        case _:
            robot_change = 'گزارشات'
    await state.update_data(robot_change=robot_change)
    await message.answer(
        f'📌 ایدی عددی چنل جدید {robot_change} را وارد کنید. درصورتی که ایدی عددی چنل خودرا ندارید از دستور /channel_id در ربات استفاده کنید',reply_markup=keyboard)
    await state.set_state(RobotSettingsStates.enter_channel_id_for_campaign_channel)


@router.message(RobotSettingsStates.enter_channel_id_for_campaign_channel)
async def change_campaign(message: types.Message, state: FSMContext):
    if message.text == '🔙':
        await robot_panel(message, state)
        return
    await state.update_data(channel_id=message.text)
    buttons = [
        [types.KeyboardButton(text='✅')],
        [types.KeyboardButton(text='❌')]
    ]
    keyboard= types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer('⁉️ ایا این تغییر را تایید میکنید؟',reply_markup=keyboard)
    await state.set_state(RobotSettingsStates.waiting_for_confirm_campaign_channel)

@router.message(RobotSettingsStates.waiting_for_confirm_campaign_channel)
async def confirm_campaign_channel(message: types.Message, state: FSMContext,session:AsyncSession):
    if message.text == '❌':
        await robot_panel(message, state)
        return
    data = await state.get_data()
    channel_id = data['channel_id']
    robot_change = data['robot_change']
    q = await session.execute(select(Settings).filter(Settings.id == 1))
    try:
        setting = q.scalar_one()
    except NoResultFound:
        setting = Settings(id=1)
        session.add(setting)
        await session.commit()
    match robot_change:
        case 'لشکرکشی':
            setting.campaign_channel_id = channel_id
        case 'توییتر':
            setting.twitter_channel_id = channel_id
        case _:
            setting.logging_channel_id = channel_id
    await session.commit()
    await message.reply('✅ با موفقیت ست شد')
    await robot_panel(message, state)


