from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot_db.db import async_session_maker
from app.bot_db.models import Realm, RealmMedia
from app.filters import IsAdmin
from app.handlers.game_handlers.game_panel import asset_panel, gm_panel
from app.handlers.game_handlers.states import AssetPanelStates, RealmsMediaStates

router = Router()


@router.message(lambda message: message.text == '|📸|- مدیریت رسانه',IsAdmin(async_session_maker=async_session_maker))
async def media_realm_panel(message: types.Message, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(Realm))
    realms = q.scalars().all()
    buttons = [
        [types.KeyboardButton(text=f'|{realm.emoji}|- {realm.name}')] for realm in realms
    ]
    buttons.append([types.KeyboardButton(text='🔙')])
    await message.reply('📃 برای کدام اقلیم میخواهید رسانه ست کنید؟',
                        reply_markup=types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True))
    await state.set_state(RealmsMediaStates.choose_realm_for_alter)


@router.message(RealmsMediaStates.choose_realm_for_alter)
async def choose_field_of_media_set(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await gm_panel(message=message, state=state)
        return
    try:
        realm_name = message.text.split('-')[1].strip()
        q = await session.execute(select(Realm.id).filter(Realm.name == realm_name))
        realm_id = q.scalar_one()
        buttons = [
            [types.KeyboardButton(text='|🛤|- لشکرکشی زمینی')],
            [types.KeyboardButton(text='|🛳|- لشکرکشی دریایی')],
            [types.KeyboardButton(text='|🚁|- لشکرکشی هوایی')],
            [types.KeyboardButton(text='|🛤|- دستور حمله زمینی')],
            [types.KeyboardButton(text='|🛳|- دستور حمله دریایی')],
            [types.KeyboardButton(text='|🚁|- دستور حمله هوایی')],
            [types.KeyboardButton(text='|🚀|- دستور حمله موشکی')],
            [types.KeyboardButton(text='|☣️|- دستور محاصره')],
            [types.KeyboardButton(text='|🔄|- تغییر مسیر')],
            [types.KeyboardButton(text='|🥷|- کمین')],
            [types.KeyboardButton(text='🔙')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True,selective=True)
        await message.answer('📃 قصد تغییر کدام بخش را دارید؟',reply_markup=reply_markup)
        await state.update_data(realm_id=realm_id)
        await state.set_state(RealmsMediaStates.choose_field_of_media_change)
    except (NoResultFound, IndexError, KeyError):
        await message.answer('❌ لطفا از دکمه ها برای انتخاب اقلیم استفاده کنید')
        await asset_panel(message=message, state=state)

@router.message(RealmsMediaStates.choose_field_of_media_change)
async def get_image_for_set_media(message: types.Message, state: FSMContext):
    if message.text == '🔙':
        await gm_panel(message=message, state=state)
        return
    field_of_change = message.text
    await state.update_data(field_of_change=field_of_change)
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer('📃 مدیای مدنظر خود  را ارسال کنید',reply_markup=reply_markup)
    await state.set_state(RealmsMediaStates.get_media_for_field_of_change)


@router.message(RealmsMediaStates.get_media_for_field_of_change)
async def perform_medie_set(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await media_realm_panel(message=message, state=state,session=session)
        return
    data = await state.get_data()
    realm_id = data['realm_id']
    q = await session.execute(select(RealmMedia).filter(RealmMedia.realm_id == realm_id))
    media_realm =q.scalar_one_or_none()
    field_of_change = data['field_of_change']
    if message.content_type == 'photo':
        media_id = message.photo[-1].file_id
    elif message.content_type == 'animation':
        media_id = message.animation.file_id
    else:
        await message.answer('یک مدیای معتبر برای این بخش ارسال کنید تنها عکس یا گیف مورد تایید میباشد')
        await asset_panel(message=message, state=state)
        return
    match field_of_change:
        case '|🛤|- لشکرکشی زمینی':
            media_realm.ground_campaign = media_id
        case '|🛳|- لشکرکشی دریایی':
            media_realm.see_campaign = media_id
        case '|🚁|- لشکرکشی هوایی':
            media_realm.air_campaign = media_id
        case '|🛤|- دستور حمله زمینی':
            media_realm.ground_attack = media_id
        case '|🛳|- دستور حمله دریایی':
            media_realm.see_attack = media_id
        case "|🚁|- دستور حمله هوایی":
            media_realm.air_attack = media_id
        case '|🚀|- دستور حمله موشکی':
            media_realm.rocket_attack = media_id
        case '|☣️|- دستور محاصره':
            media_realm.siege = media_id
        case '|🔄|- تغییر مسیر':
            media_realm.change_direction = media_id
        case '|🥷|- کمین':
            media_realm.ambush = media_id
        case _:
            await media_realm_panel(message=message, state=state,session=session)
            return
    await session.commit()
    await message.answer('✅ با موفقیت ست شد')
    await media_realm_panel(message=message, state=state,session=session)


