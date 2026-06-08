import json
from datetime import datetime
from aiogram.exceptions import TelegramBadRequest
from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from aiogram.types import InputFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import noload, selectinload, load_only

from bot_instance import bot
from .states import PlayerPanelStates
from .user_game_handlers import player_panel
from ..game_handlers.states import CastlePanelStates
from ...bot_db.models import Castle, CastleWorkShop, WorkshopUpgradeCost, WorkShopWorkerUpgradeCost, Item, Worker, \
    CastleItems, CastleWorkers, OtherLimitation, WarTool, CastleWarTool, CastlePort, PortUpgradeCost, \
    PortUpgradeWorkerCost, Boat, CastleBoat, Settings, Realm, Soldier, CastleSoldiers, RealmMedia

router = Router()


@router.callback_query(PlayerPanelStates.enter_war_panel)
async def war_panel_parts(callback_query: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(Settings).limit(1))
    settings = q.scalar_one()
    if callback_query.data == 'war_tool_panel':
        buttons = [
            [types.InlineKeyboardButton(text='🏗 ارتقای کارگاه ادوات', callback_data='upgrade_workshop')],
            [types.InlineKeyboardButton(text='🛠 ساخت ادوات', callback_data='make_wartooll')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_war_panell')]
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback_query.message.edit_text('به کارگاه ادوات خوش امدید فعالیت مدنظر خود را انتخاب کنید',
                                               reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.enter_work_shop)
    elif callback_query.data == 'ship_panel':
        buttons = [
            [types.InlineKeyboardButton(text='🏗 ارتقای  بندر', callback_data='upgrade_port')],
            [types.InlineKeyboardButton(text='🛠 ساخت کشتی', callback_data='make_ship')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_warr_panel')]
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback_query.message.edit_text('به بندر خوش امدید فعالیت مدنظر خود را انتخاب کنید',
                                               reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.enter_port)
    elif callback_query.data == 'send_move_command':
        if settings.is_active:
            buttons = []
            if settings.is_ground_campaign_on:
                buttons.append([
                    types.InlineKeyboardButton(text='🏞 لشکرکشی زمینی', callback_data='ground_campaign')
                ])
            if settings.is_see_campaign_on:
                buttons.append([
                    types.InlineKeyboardButton(text='🌊  لشکرکشی دریایی', callback_data='see_campaign')
                ])
            if settings.is_air_campaign_on:
                buttons.append([
                    types.InlineKeyboardButton(text='🚁 لشکرکشی هوایی', callback_data='air_campaign')
                ])
            buttons.append([types.InlineKeyboardButton(text='🔙',callback_data='back_omm')])
            reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
            await callback_query.message.edit_text('نوع لشکرکشی را انتخاب کتید 📌', reply_markup=reply_markup)
            await state.set_state(PlayerPanelStates.choose_realm_from_campaign)
            return
    elif callback_query.data == 'send_siege_command':
        if settings.is_active:
            q = await session.execute(select(Realm).options(load_only(Realm.name,Realm.id),noload(Realm.castles)))
            realms = q.scalars().all()
            buttons = [
                [types.InlineKeyboardButton(text=realm.name,callback_data=f'{realm.id}')] for realm in realms
            ]
            buttons.append([types.InlineKeyboardButton(text='🔙',callback_data='very_back')])
            reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
            await callback_query.message.edit_text('قلعه ای که قصد محاصره ان را دارید را انتخاب کنید',reply_markup=reply_markup)
            await state.set_state(PlayerPanelStates.choose_realm_siege)
    elif callback_query.data == 'send_attack_command':
        if settings.is_active:
            buttons = []
            if settings.is_ground_attack_on:
                buttons.append([types.InlineKeyboardButton(text='دستور حمله زمینی',callback_data='ground_attack')])
            if settings.is_see_attack_on:
                buttons.append([types.InlineKeyboardButton(text='دستور حمله دریایی',callback_data='see_attack')])
            if settings.is_air_attack_on:
                buttons.append([types.InlineKeyboardButton(text='دستور حمله هوایی',callback_data='air_attack')])
            if settings.is_rocket_attack_on:
                buttons.append([types.InlineKeyboardButton(text='دستور حمله موشکی',callback_data='rocket_attack')])
            buttons.append([types.InlineKeyboardButton(text='🔙',callback_data='back_to_warr_panel')])
            reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
            await callback_query.message.edit_text('نوع دستور حمله را انتخاب کنید',reply_markup=reply_markup)
            await state.set_state(PlayerPanelStates.choose_kind_attack)
    elif callback_query.data == 'back_to_player_panel_from_www':
        await player_panel(message=callback_query.message,state=state,session=session)
        await callback_query.message.delete()
        return

@router.callback_query(PlayerPanelStates.choose_kind_attack)
async def get_kind_attack(callback_query,state:FSMContext,session:AsyncSession):
    if callback_query.data == 'back_to_warr_panel':
        await callback_query.message.delete()
        await player_panel(message=callback_query.message,state=state,session=session)
    kind_attack = callback_query.data
    await state.update_data(kind_attack=kind_attack)
    q = await session.execute(select(Realm).options(load_only(Realm.name, Realm.id), noload(Realm.castles)))
    realms = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=realm.name, callback_data=f'{realm.id}')] for realm in realms
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='very_back')])
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback_query.message.edit_text('قلعه ای که قصد حمله به ان را دارید را انتخاب کنید',
                                           reply_markup=reply_markup)
    await state.set_state(PlayerPanelStates.choose_realm_attack)
@router.callback_query(PlayerPanelStates.choose_realm_siege)
async def ask_for_castle_siege(callback_query: types.CallbackQuery, state: FSMContext,session: AsyncSession):
    if callback_query.data == 'very_back':
        buttons = [
            [types.InlineKeyboardButton(text='⚙️ ساخت ادوات', callback_data='war_tool_panel')],
            [types.InlineKeyboardButton(text='⛵️ کشتی سازی', callback_data='ship_panel')],
            [types.InlineKeyboardButton(text='🪖  لشکرکشی', callback_data='send_move_command')],
            [types.InlineKeyboardButton(text='🔔 دستور محاصره', callback_data='send_siege_command')],
            [types.InlineKeyboardButton(text='☠️ دستور حمله', callback_data='send_attack_command')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_player_panel_from_www')],
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback_query.message.edit_text('🤴🏼 سرورم فعالیت نظامی مدنظر خود را انتخاب کنید',
                                               reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.enter_war_panel)
        return
    realm_id = callback_query.data
    q = await session.execute(select(Castle.castle_name).filter(Castle.realm_id == realm_id))
    castles = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=castle,callback_data=castle)] for castle in castles
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='very_back_2')])
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback_query.message.edit_text('قلعه ای که قصد محاصره ان را دارید را انتخاب کنید',
                                           reply_markup=reply_markup)
    await state.set_state(PlayerPanelStates.choose_castle_siege)
@router.callback_query(PlayerPanelStates.choose_realm_attack)
async def ask_for_castle_attack(callback_query: types.CallbackQuery, state: FSMContext,session: AsyncSession):
    if callback_query.data == 'very_back':
        buttons = [
            [types.InlineKeyboardButton(text='⚙️ ساخت ادوات', callback_data='war_tool_panel')],
            [types.InlineKeyboardButton(text='⛵️ کشتی سازی', callback_data='ship_panel')],
            [types.InlineKeyboardButton(text='🪖  لشکرکشی', callback_data='send_move_command')],
            [types.InlineKeyboardButton(text='🔔 دستور محاصره', callback_data='send_siege_command')],
            [types.InlineKeyboardButton(text='☠️ دستور حمله', callback_data='send_attack_command')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_player_panel_from_www')],
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback_query.message.edit_text('🤴🏼 سرورم فعالیت نظامی مدنظر خود را انتخاب کنید',
                                               reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.enter_war_panel)
        return
    realm_id = callback_query.data
    q = await session.execute(select(Castle.castle_name).filter(Castle.realm_id == realm_id))
    castles = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=castle, callback_data=castle)] for castle in castles
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='very_back_2')])
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback_query.message.edit_text('قلعه ای که قصد حمله به ان را دارید را انتخاب کنید',
                                           reply_markup=reply_markup)
    await state.set_state(PlayerPanelStates.choose_castle_attack)



@router.callback_query(PlayerPanelStates.choose_castle_attack)
async def ask_for_confirm_attack(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'very_back_2':
        q = await session.execute(select(Realm).options(load_only(Realm.name, Realm.id), noload(Realm.castles)))
        realms = q.scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=realm.name, callback_data=f'{realm.id}')] for realm in realms
        ]
        buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='very_back')])
        await state.set_state(PlayerPanelStates.choose_realm_siege)
        return
    castle_name = callback.data
    await state.update_data(siege_castle_name=castle_name)
    q = await session.execute(select(Soldier).options(load_only(Soldier.name),noload(Soldier.soldier_consumes),noload(Soldier.camps)))
    soldiers = q.scalars().all()
    l_soldiers = [f'{soldier.name} : 0' for soldier in soldiers]
    q = await session.execute(select(WarTool).options(load_only(WarTool.name),noload(WarTool.castles_wartool),))
    wartools = q.scalars().all()
    l_wartools = [f'{wartool.name }: 0' for wartool in wartools]
    q = await session.execute(select(Boat).options(load_only(Boat.name),noload(Boat.castle_boats)))
    boats = q.scalars().all()
    l_boats = [f'{boat.name} : 0'for boat in boats]
    l_soldiers.extend(l_boats)
    l_soldiers.extend(l_wartools)
    await callback.message.edit_text('امار ارتش خود را در این حمله ارسال کنید')
    await callback.message.answer('\n'.join(l_soldiers))
    await state.set_state(PlayerPanelStates.ask_army_attack)
@router.callback_query(PlayerPanelStates.choose_castle_siege)
async def ask_for_confirm_siege(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'very_back_2':
        q = await session.execute(select(Realm).options(load_only(Realm.name, Realm.id), noload(Realm.castles)))
        realms = q.scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=realm.name, callback_data=f'{realm.id}')] for realm in realms
        ]
        buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='very_back')])
        await state.set_state(PlayerPanelStates.choose_realm_siege)
        return
    castle_name = callback.data
    await state.update_data(siege_castle_name=castle_name)
    q = await session.execute(select(Soldier).options(load_only(Soldier.name),noload(Soldier.soldier_consumes),noload(Soldier.camps)))
    soldiers = q.scalars().all()
    l_soldiers = [f'{soldier.name} : 0' for soldier in soldiers]
    q = await session.execute(select(WarTool).options(load_only(WarTool.name),noload(WarTool.castles_wartool),))
    wartools = q.scalars().all()
    l_wartools = [f'{wartool.name }: 0' for wartool in wartools]
    q = await session.execute(select(Boat).options(load_only(Boat.name),noload(Boat.castle_boats)))
    boats = q.scalars().all()
    l_boats = [f'{boat.name} : 0'for boat in boats]
    l_soldiers.extend(l_boats)
    l_soldiers.extend(l_wartools)
    await callback.message.edit_text('امار ارتش خود را در این محاصره ارسال کنید')
    await callback.message.answer('\n'.join(l_soldiers))
    await state.set_state(PlayerPanelStates.ask_army_siege)





@router.message(PlayerPanelStates.ask_army_attack)
async def army_attack(message: types.Message, state: FSMContext):
    army_siege_msg = message.text
    await state.update_data(army_siege_msg=army_siege_msg)
    buttons = [
        [types.InlineKeyboardButton(text='✅',callback_data='accept_attack')],
        [types.InlineKeyboardButton(text='❌',callback_data='dont_accept_attack')],
    ]
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer('ایا حمله را تایید میکنید؟',reply_markup=reply_markup)
    await state.set_state(PlayerPanelStates.confirm_attack)

@router.message(PlayerPanelStates.ask_army_siege)
async def army_siege(message: types.Message, state: FSMContext):
    army_siege_msg = message.text
    await state.update_data(army_siege_msg=army_siege_msg)
    buttons = [
        [types.InlineKeyboardButton(text='✅',callback_data='accept_siege')],
        [types.InlineKeyboardButton(text='❌',callback_data='dont_accept_siege')],
    ]
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer('ایا محاصره را تایید میکنید؟',reply_markup=reply_markup)
    await state.set_state(PlayerPanelStates.confirm_siege)
@router.callback_query(PlayerPanelStates.confirm_siege)
async def do_siege(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'accept_siege':
        data = await state.get_data()
        castle_name = data['castle_name']
        army_siege_msg = data['army_siege_msg']
        siege_castle_name = data['siege_castle_name']
        q = await session.execute(select(Castle.chat_id).filter(Castle.castle_name == siege_castle_name))
        siege_chat_id = q.scalar_one_or_none()
        msg = f"""⚔️|-قلعه {siege_castle_name} توسط قوای [ {castle_name} ] محاصره شد."""
        castle_realm = data['castle_realm']
        q = await session.execute(select(Realm).filter(Realm.name == castle_realm).options(noload(Realm.castles)))
        realm = q.scalar_one_or_none()
        realm_media: RealmMedia = realm.realm_media
        siege_photo = realm_media.siege
        try:
            q = await session.execute(select(Settings).limit(1))
            settings = q.scalar_one_or_none()
            await bot.send_photo(chat_id=settings.campaign_channel_id, photo=siege_photo, caption=msg)
            await bot.send_photo(settings.logging_channel_id, caption=f'{msg} \n {army_siege_msg}',photo=siege_photo)
            await bot.send_photo(chat_id=siege_chat_id, caption=msg,photo=siege_photo)
            await callback.message.edit_text(' محاصره با موفقیت انجام شد  ')
            await callback.message.delete()
        except Exception as e:
            print(e)
            await state.clear()
    else:
        await callback.message.delete()
        await state.clear()
        await player_panel(message=callback.message,state=state,session=session)
        return

@router.callback_query(PlayerPanelStates.confirm_attack)
async def do_attack(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'accept_attack':
        data = await state.get_data()
        castle_name = data['castle_name']
        lord_name = data['lord_name']
        army_siege_msg = data['army_siege_msg']
        siege_castle_name = data['siege_castle_name']
        q = await session.execute(select(Castle.chat_id).filter(Castle.castle_name == siege_castle_name))
        siege_chat_id = q.scalar_one_or_none()
        msg = f"""⚔️دستور حمله ارتش «{castle_name}» به «{siege_castle_name}» صادر شد.

👤فرمانده : {lord_name}
🗣سناریو نبرد را طبق اعلام ادمین جنگ ارسال کنید."""
        castle_realm = data['castle_realm']
        q = await session.execute(select(Realm).filter(Realm.name == castle_realm).options(noload(Realm.castles)))
        realm = q.scalar_one_or_none()
        realm_media: RealmMedia = realm.realm_media
        kind_attack = data['kind_attack']
        if kind_attack == 'ground_attack':
            attack_photo = realm_media.ground_attack
        elif kind_attack == 'see_attack':
            attack_photo = realm_media.see_attack
        elif kind_attack == 'air_attack':
            attack_photo = realm_media.air_attack
        else:
            attack_photo = realm_media.rocket_attack
        try:
            q = await session.execute(select(Settings).limit(1))
            settings = q.scalar_one_or_none()
            await bot.send_photo(chat_id=settings.campaign_channel_id, photo=attack_photo, caption=msg)
            await bot.send_photo(settings.logging_channel_id, caption=f'{msg} \n {army_siege_msg}',photo=attack_photo)
            await bot.send_photo(chat_id=siege_chat_id, caption=msg,photo=attack_photo)
            await callback.message.answer(' دستور حمله با موفقیت انجام شد  ')
            await callback.message.delete()
        except Exception as e:
            print(e)
            await state.clear()
    else:
        await callback.message.delete()
        await state.clear()
        await player_panel(message=callback.message,state=state,session=session)
        return

@router.callback_query(PlayerPanelStates.choose_realm_from_campaign)
async def get_realm_from_campaign(callback_query: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback_query.data == 'back_omm':
        buttons = [
            [types.InlineKeyboardButton(text='⚙️ ساخت ادوات', callback_data='war_tool_panel')],
            [types.InlineKeyboardButton(text='⛵️ کشتی سازی', callback_data='ship_panel')],
            [types.InlineKeyboardButton(text='🪖  لشکرکشی', callback_data='send_move_command')],
            [types.InlineKeyboardButton(text='🔔 دستور محاصره', callback_data='send_siege_command')],
            [types.InlineKeyboardButton(text='☠️ دستور حمله', callback_data='send_attack_command')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_player_panel_from_www')],
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback_query.message.edit_text('🤴🏼 سرورم فعالیت نظامی مدنظر خود را انتخاب کنید', reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.enter_war_panel)
        return
    campaign_type = callback_query.data
    await state.update_data(campaign_type=campaign_type)
    q = await session.execute(select(Realm).options(noload(Realm.castles), noload(Realm.realm_media)))
    realms = q.scalars().all()
    await state.update_data(realms=realms)
    buttons = [
        [types.InlineKeyboardButton(text=realm.name, callback_data=f'{realm.id}')] for realm in realms
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='back_to_war_panel')])
    await callback_query.message.edit_text('مبدا خود را انتخاب کنید. 📌',
                                           reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
    await state.set_state(PlayerPanelStates.choose_castle_from_campaign)


@router.callback_query(PlayerPanelStates.choose_castle_from_campaign)
async def get_castle_from_campaign(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'back_to_war_panel':
        await callback.message.delete()
        await player_panel(message=callback.message, state=state, session=session)
        return
    realm_id = callback.data
    q = await session.execute(select(Castle.castle_name).filter(Castle.realm_id == realm_id))
    castles = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=castle, callback_data=castle)] for castle in castles
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='back_to_war_panel')])
    await callback.message.edit_text('مبدا خود را انتخاب کنید. 📌',
                                     reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
    await state.set_state(PlayerPanelStates.choose_realm_to_campaign)


@router.callback_query(PlayerPanelStates.choose_realm_to_campaign)
async def get_realm_to_campaign(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'back_to_war_panel':
        await callback.message.delete()
        await player_panel(message=callback.message, state=state, session=session)
        return
    from_castle = callback.data
    await state.update_data(from_castle=from_castle)
    data = await state.get_data()
    realms = data['realms']
    buttons = [
        [types.InlineKeyboardButton(text=realm.name, callback_data=f'{realm.name}:{realm.id}')] for realm in realms
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='back_to_war_panel')])
    await callback.message.edit_text('مقصد خود را انتخاب کنید. 📌',
                                     reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
    await state.set_state(PlayerPanelStates.choose_castle_to_campaign)


@router.callback_query(PlayerPanelStates.choose_castle_to_campaign)
async def get_castle_to_campaign(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'back_to_war_panel':
        await callback.message.delete()
        await state.clear()
        return
    to_realm_name, realm_id = callback.data.split(':')
    await state.update_data(to_realm_name=to_realm_name)
    q = await session.execute(
        select(Castle.castle_name).filter(Castle.realm_id == int(realm_id)))
    castles = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=castle, callback_data=castle)] for castle in castles
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='back_to_war_panel')])
    await callback.message.edit_text('مقصد خود را انتخاب کنید. 📌',
                                     reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
    await state.set_state(PlayerPanelStates.ask_for_army)


@router.callback_query(PlayerPanelStates.ask_for_army)
async def ask_for_army_player(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'back_to_war_panel':
        await callback.message.delete()
        await state.clear()
        return
    to_castle = callback.data
    await state.update_data(to_castle=to_castle)
    await callback.message.answer('از فرم زیر برای ارسال امار ارتش خود استفاده کنید 📌')
    data = await state.get_data()
    campaign_type = data['campaign_type']
    castle_id = data['castle_id']
    await callback.message.answer(f'{castle_id}')
    q = await session.execute(select(CastleSoldiers).filter(CastleSoldiers.castle_id == castle_id))
    c_soldiers = q.scalars().all()
    l_form = [f'{soldier.soldier.name}: {soldier.value_amount}' for soldier in c_soldiers]
    q = await session.execute(select(CastleWarTool).filter(CastleWarTool.castle_id == castle_id))
    c_wartools = q.scalars().all()
    l_wartool = [f'{c_wartool.wartool.name} : {c_wartool.amount}' for c_wartool in c_wartools]
    l_form.extend(l_wartool)
    buttona = [
        [types.InlineKeyboardButton(text='🔙', callback_data='back_to_war_panel')],
    ]
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttona)
    if campaign_type == 'see_campaign':
        q = await session.execute(
            select(CastleBoat).filter(CastleBoat.castle_id == castle_id, CastleBoat.amount > 0).options(
                selectinload(CastleBoat.boat)))
        castle_boats = q.scalars().all()
        l_boats = [f'{castle_boat.boat.name} : {castle_boat.amount}' for castle_boat in castle_boats]
        l_form.extend(l_boats)
        await callback.message.answer('\n'.join(l_form), reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.check_boats)
    else:
        await callback.message.answer('\n'.join(l_form), reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.ask_for_time)

    await callback.message.delete()

@router.message(PlayerPanelStates.ask_for_time)
async def get_time_for_move(message: types.Message, state: FSMContext, session: AsyncSession):
    form = message.text
    await state.update_data(form_army=form)
    now = datetime.now()
    formatted_time = now.strftime("%m/%d %H:%M")
    buttona = [
        [types.InlineKeyboardButton(text='🔙', callback_data='back_to_war_panel')],
    ]
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttona)
    await message.answer(f'زمان  رسیدن ارتش خود را به مقصد ارسال کنید \n {formatted_time}', reply_markup=reply_markup)
    await state.set_state(PlayerPanelStates.ask_for_confirm_move)

@router.message(PlayerPanelStates.check_boats)
async def check_boat(message: types.Message, state: FSMContext, session: AsyncSession):
    form = message.text
    l_form = form.split('\n')
    data = await state.get_data()
    castle_id = data['castle_id']
    needed_boat_space = 0
    boat_space = 0
    try:
        for form_data in l_form:
            name, amount = form_data.split(':')
            name = name.strip()
            amount = int(amount)
            q = await session.execute(
                select(Soldier).filter(Soldier.name == name).options(noload(Soldier.soldier_consumes),
                                                                     noload(Soldier.castles_with_this_soldier)))
            soldier = q.scalar_one_or_none()
            if soldier:
                needed_boat_space += int(amount) * soldier.boat_space
            else:
                q = await session.execute(select(WarTool).filter(WarTool.name == name).options(
                    noload(WarTool.castles_wartool)))
                wartool = q.scalar_one_or_none()
                if wartool:
                    needed_boat_space += int(amount) * wartool.boat_space
                else:
                    q = await session.execute(select(Boat).filter(Boat.name == name).options(noload(Boat.castle_boats)))
                    boat = q.scalar_one_or_none()
                    if boat:
                        q = await session.execute(
                            select(CastleBoat).filter(CastleBoat.castle_id == castle_id,
                                                      CastleBoat.boat_id == boat.id).options(noload(CastleBoat.castle),
                                                                                             noload(CastleBoat.boat)))
                        castle_boat = q.scalar_one_or_none()
                        if castle_boat.amount < amount:
                            await message.answer(f' را به میزانی که وارد کردید ندارد {boat.name} سرورم این قلعه ')
                            await state.clear()
                            return
                        boat_space += boat.maximum_capacity * amount
                    else:
                        await message.answer('لطفا از فرم به درستی استفاده کنید و چیزی به ان اضافه نکنید')
                        await state.clear()
                        return
        if needed_boat_space > boat_space:
            await message.answer('❌❌❌❌فضای کشتی کافی نیست')
            await state.clear()
            return
        await state.set_state(PlayerPanelStates.ask_for_time)
        await get_time_for_move(message, state, session=session)
    except (ValueError, TypeError, IndexError, KeyError):
        await message.answer('لطفا از فرم به درستی استفاده کنید')
        await state.clear()
        return




@router.callback_query(PlayerPanelStates.ask_for_confirm_move)
async def do_cancel(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    return


@router.message(PlayerPanelStates.ask_for_confirm_move)
async def ask_for_confirm(message: types.Message, state: FSMContext):
    get_time = message.text
    await state.update_data(get_time=get_time)
    buttons = [
        [types.InlineKeyboardButton(text='✅', callback_data='confirm_movement_infinite')],
        [types.InlineKeyboardButton(text='❌', callback_data='cancel_movement_infinite')],
    ]
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer('ایا این لشکرکشی را تایید میکنید؟ 📌', reply_markup=reply_markup)
    await state.set_state(PlayerPanelStates.do_move)


@router.callback_query(PlayerPanelStates.do_move)
async def do_movement(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'confirm_movement_infinite':
        data = await state.get_data()
        castle_name = data['castle_name']
        from_castle = data['from_castle']
        to_realm_name = data['to_realm_name']
        to_castle = data['to_castle']
        q = await session.execute(select(Castle.chat_id).filter(Castle.castle_name == to_castle))
        to_chat_id = q.scalar_one_or_none()
        castle_realm = data['castle_realm']
        get_time = data['get_time']
        campaign_type = data['campaign_type']
        form_army = data['form_army']
        q = await session.execute(select(Realm).filter(Realm.name == castle_realm).options(noload(Realm.castles),
                                                                                           selectinload(
                                                                                               Realm.realm_media)))
        realm = q.scalar_one_or_none()
        realm_media: RealmMedia = realm.realm_media
        msg = f"""|{realm.emoji}|- لشکریان «{castle_name}» از «{from_castle}» به طرف «{to_castle}» در «{to_realm_name}» حرکت کردند.
    
    🔜رسیدن در: {get_time}
        """
        if campaign_type == 'ground_campaign':
            media = realm_media.ground_campaign
        elif campaign_type == 'see_campaign':
            media = realm_media.see_campaign
            msg =  f"""|{realm.emoji}|- ناوگان های «{castle_name}» از «{from_castle}» به طرف «{to_castle}» در «{to_realm_name}» حرکت کردند.
    
    🔜رسیدن در: {get_time}
        """
        else:
            media = realm_media.air_campaign
        q = await session.execute(select(Settings).limit(1))
        settings = q.scalar_one_or_none()
        try:
            if media:
                await bot.send_photo(photo=media, chat_id=settings.campaign_channel_id, caption=msg)
                await callback.message.answer_photo(photo=media, caption=msg)
                await bot.send_photo(photo=media,chat_id=to_chat_id, caption=msg)
            else:
                await bot.send_message( chat_id=settings.campaign_channel_id, text=msg)
                await callback.message.answer(text=msg)
                await bot.send_message(chat_id=to_chat_id, text=msg)
        except TelegramBadRequest:
            bot.send_animation(animation=media, chat_id=settings.campaign_channel_id, caption=msg)
            await callback.message.answer_animation(animation=media, caption=msg)
        await bot.send_message(chat_id=settings.logging_channel_id, text=f'{msg}\n {form_army}')
        await callback.message.edit_text('لشکرکشی با موفقیت انجام شد')
        await state.clear()


@router.callback_query(PlayerPanelStates.enter_work_shop)
async def work_shop_player_parts(callback_query: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    castle_id = data['castle_id']
    q = await session.execute(
        select(Castle).filter(Castle.id == castle_id).options(noload(Castle.castle_camps),
                                                              noload(Castle.castle_buildings),
                                                              noload(Castle.castle_soldiers),
                                                              noload(Castle.castle_buildings), noload(Castle.realm),
                                                              noload(Castle.lord),
                                                              selectinload(Castle.castle_workshop)))
    castle = q.unique().scalar_one_or_none()
    castle_workshop: CastleWorkShop = castle.castle_workshop
    level_workshop = castle_workshop.level
    if callback_query.data == 'back_to_war_panell':
        await callback_query.message.delete()
        await player_panel(message=callback_query.message, state=state, session=session)
        return
    elif callback_query.data == 'upgrade_workshop':
        q = await session.execute(
            select(WorkshopUpgradeCost).filter(WorkshopUpgradeCost.level == castle_workshop.level + 1))
        upgrade_cost = json.loads(q.scalar_one_or_none().workshop_creation_cost)
        q = await session.execute(select(OtherLimitation).filter(OtherLimitation.name_limitaion == 'workshop_limit'))
        castle_limitation = json.loads(q.scalar_one_or_none().limitaion)
        print(castle_limitation)
        current_max_level = castle_limitation[f'{castle.level}']
        if level_workshop < current_max_level:
            if upgrade_cost:
                l_cost = []
                for item_id, cost in upgrade_cost.items():
                    q = await session.execute(select(Item.name).filter(Item.id == item_id))
                    item_name = q.scalar_one_or_none()
                    l_cost.append(f'{item_name}: {cost}')
                q = await session.execute(
                    select(WorkShopWorkerUpgradeCost).filter(
                        WorkShopWorkerUpgradeCost.level == castle_workshop.level + 1))
                worker_upgrades_cost = json.loads(q.scalar_one_or_none().workshop_creation_worker_cost)
                if worker_upgrades_cost:
                    for worker_id, cost in worker_upgrades_cost.items():
                        q = await session.execute(select(Worker.name).filter(Worker.id == worker_id))
                        worker_name = q.scalar_one_or_none()
                        l_cost.append(f'{worker_name}: {cost}')
                form = '\n'.join(l_cost)
                buttons = [
                    [types.InlineKeyboardButton(text='✅', callback_data='accept_upgrade_workshop')],
                    [types.InlineKeyboardButton(text='❌', callback_data='reject_upgrade_workshop')],
                ]
                reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
                await callback_query.message.edit_text(f''':هستید هزینه ارتقا {castle_workshop.level + 1} شما درحال ارتقای کارگاه ادوات خود به لول 
    {form}
    ایا تایید میکنید؟''', reply_markup=reply_markup)
                await state.update_data(upgrade_cost=upgrade_cost, worker_upgrades_cost=worker_upgrades_cost)
                await state.set_state(PlayerPanelStates.update_work_shop)
            else:
                await callback_query.message.edit_text('کارگاه مکس شده است')
        else:
            await callback_query.message.edit_text('شما به حداکثر لول در این لول قلعه رسیدید.')
            await state.clear()

    elif callback_query.data == 'make_wartooll':
        realm_name = data['castle_realm']
        q = await session.execute(
            select(WarTool).filter(WarTool.creatable_at_work_shop_level <= level_workshop,
                                   WarTool.realm.in_(['general', f'{realm_name}'])))
        wartools = q.scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=f'{wartool.emoji} {wartool.name}', callback_data=f'{wartool.name}')] for
            wartool in wartools
        ]
        buttons.append([types.InlineKeyboardButton(text='back', callback_data='back_to_war_ppanel')])
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback_query.message.edit_text('قصد ساخت کدام ادوات را دارید؟', reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.choose_wartool_to_build)


@router.callback_query(PlayerPanelStates.enter_port)
async def port_action(callback_query: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    castle_id = data['castle_id']
    q = await session.execute(
        select(Castle).filter(Castle.id == castle_id).options(noload(Castle.castle_camps),
                                                              noload(Castle.castle_buildings),
                                                              noload(Castle.castle_soldiers),
                                                              noload(Castle.castle_buildings), noload(Castle.realm),
                                                              noload(Castle.lord),
                                                              selectinload(Castle.castle_port)))
    castle = q.unique().scalar_one_or_none()
    castle_port: CastlePort = castle.castle_port
    level_workshop = castle_port.level
    if callback_query.data == 'back_to_warr_panel':
        await callback_query.message.delete()
        await player_panel(message=callback_query.message, state=state, session=session)
        return
    elif callback_query.data == 'upgrade_port':
        q = await session.execute(select(PortUpgradeCost).filter(PortUpgradeCost.port_level == level_workshop + 1))
        upgrade_cost: dict = json.loads(q.scalar_one().port_upgrade_cost)
        q = await session.execute(select(OtherLimitation).filter(OtherLimitation.name_limitaion == 'port_limit'))
        castle_limitation = json.loads(q.scalar_one_or_none().limitaion)
        current_max_level = castle_limitation[f'{castle.level}']
        if level_workshop < current_max_level:
            if upgrade_cost:
                l_cost = []
                for item_id, cost in upgrade_cost.items():
                    q = await session.execute(select(Item.name).filter(Item.id == item_id))
                    item_name = q.scalar_one_or_none()
                    l_cost.append(f'{item_name}: {cost}')
                q = await session.execute(
                    select(PortUpgradeWorkerCost).filter(
                        PortUpgradeWorkerCost.port_level == castle_port.level + 1))
                upgrade_worker_cost = q.scalar_one_or_none()
                if upgrade_worker_cost:
                    worker_upgrades_cost = json.loads(upgrade_worker_cost.port_upgrade_worker_cost)
                    await state.update_data(worker_upgrade_cost=worker_upgrades_cost)
                    for worker_id, cost in worker_upgrades_cost.items():
                        q = await session.execute(select(Worker.name).filter(Worker.id == worker_id))
                        worker_name = q.scalar_one_or_none()
                        l_cost.append(f'{worker_name}: {cost}')
                form = '\n'.join(l_cost)
                buttons = [
                    [types.InlineKeyboardButton(text='✅', callback_data='accept_upgrade_port')],
                    [types.InlineKeyboardButton(text='❌', callback_data='reject_upgrade_port')],
                ]
                reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
                await callback_query.message.edit_text(f''':هستید هزینه ارتقا {castle_port.level + 1} شما درحال ارتقای  بندر خود به لول 
    {form}
    ایا تایید میکنید؟''', reply_markup=reply_markup)
                await state.update_data(upgrade_cost=upgrade_cost)
                await state.set_state(PlayerPanelStates.update_port)
            else:
                await callback_query.message.edit_text('بندر مکس شده است')
        else:
            await callback_query.message.edit_text('شما به حداکثر لول در این لول قلعه رسیدید.')
            await state.clear()

    elif callback_query.data == 'make_ship':
        realm_name = data['castle_realm']
        q = await session.execute(
            select(Boat).filter(Boat.creatable_at_port_level <= level_workshop,
                                Boat.realm.in_(['general', f'{realm_name}'])))
        boats = q.scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=f'{boat.emoji} {boat.name}', callback_data=f'{boat.name}')] for
            boat in boats
        ]
        buttons.append([types.InlineKeyboardButton(text='back', callback_data='back_to_war')])
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback_query.message.edit_text('قصد ساخت کدام کشتی را دارید؟', reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.choose_ship_to_build)


@router.callback_query(PlayerPanelStates.choose_wartool_to_build)
async def ask_for_war_tool_amount(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'back_to_war_ppanel':
        buttons = [
            [types.InlineKeyboardButton(text='🏗 ارتقای کارگاه ادوات', callback_data='upgrade_workshop')],
            [types.InlineKeyboardButton(text='🛠 ساخت ادوات', callback_data='make_wartooll')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_war_panell')]
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback.message.edit_text('به کارگاه ادوات خوش امدید فعالیت مدنظر خود را انتخاب کنید',
                                         reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.enter_work_shop)
        return
    war_tool_name = callback.data
    await state.update_data(wartool_name=war_tool_name)
    buttons = [
        [types.InlineKeyboardButton(text='🔙', callback_data='back_to_creation_war_tool')]
    ]
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text('قصد ساخت چه مقدار ازین ادوات را داربد؟', reply_markup=reply_markup)
    await state.set_state(PlayerPanelStates.send_amount_wartool_to_build)


@router.callback_query(PlayerPanelStates.choose_ship_to_build)
async def ask_for_ship_amount(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'back_to_war':
        buttons = [
            [types.InlineKeyboardButton(text='🏗 ارتقای  بندر', callback_data='upgrade_port')],
            [types.InlineKeyboardButton(text='🛠 ساخت کشتی', callback_data='make_ship')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_warr_panel')]
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback.message.edit_text('به بندر خوش امدید فعالیت مدنظر خود را انتخاب کنید',
                                         reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.enter_port)
        return
    ship_name = callback.data
    await state.update_data(ship_name=ship_name)
    buttons = [
        [types.InlineKeyboardButton(text='🔙', callback_data='back_to_creation_war_tool')]
    ]
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text('قصد ساخت چه مقدار ازین کشتی را داربد؟', reply_markup=reply_markup)
    await state.set_state(PlayerPanelStates.send_amount_ship_to_build)


@router.callback_query(PlayerPanelStates.send_amount_wartool_to_build)
async def back_to_tool_creation(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'back_to_creation_war_tool':
        await callback.message.edit_text('ساخت ادوات کنسل شد')
        await state.clear()
        return


@router.callback_query(PlayerPanelStates.send_amount_ship_to_build)
async def back_to_ship_creation(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'back_to_creation_war_tool':
        await callback.message.edit_text('ساخت کشتی کنسل شد')
        await state.clear()
        return


@router.message(PlayerPanelStates.send_amount_ship_to_build)
async def perform_ship_creation(message: types.Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    ship_name = data['ship_name']
    castle_id = data['castle_id']
    q = await session.execute(select(Boat).filter(Boat.name == ship_name))
    ship = q.scalar_one_or_none()
    try:
        amount = int(message.text)
        creation_cost = json.loads(ship.boat_creation_cost)
        for item_id, cost in creation_cost.items():
            actual_cost = int(cost) * amount
            q = await session.execute(
                select(CastleItems).filter(CastleItems.item_id == item_id, CastleItems.castle_id == castle_id))
            castle_item = q.scalar_one_or_none()
            if castle_item.value_amount < actual_cost:
                await message.answer(f'را ندارید {castle_item.item.name} شما به اندازه کافی ')
                await message.delete()
                await session.rollback()
                await state.clear()
                return
            castle_item.value_amount -= actual_cost
        q = await session.execute(
            select(CastleBoat).filter(CastleBoat.castle_id == castle_id, CastleBoat.boat_id == ship.id))
        castle_tool = q.scalar_one_or_none()
        castle_tool.amount += amount
        await session.commit()
        await message.answer('ساخته شد.')
    except ValueError:
        await message.delete_reply_markup()
        await message.answer('عدد مثبت و کامل وارد کنید')
        await state.clear()


@router.callback_query(PlayerPanelStates.update_work_shop)
async def perform_up_workshop(callback_query: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback_query.data == 'accept_upgrade_workshop':
        data = await state.get_data()
        castle_id = data['castle_id']
        upgrade_cost = data['upgrade_cost']
        worker_upgrades_cost = data['worker_upgrades_cost']
        for item_id, cost in upgrade_cost.items():
            q = await session.execute(
                select(CastleItems).filter(CastleItems.castle_id == int(castle_id), CastleItems.item_id == item_id))

            castle_item = q.scalar_one_or_none()
            if castle_item.value_amount < cost:
                await callback_query.message.answer(f'به اندازه کافی ندارید {castle_item.item.name} شما')
                await state.clear()
                await callback_query.message.delete()
                await session.rollback()
                return
            castle_item.value_amount -= int(cost)
        for worker_id, cost in worker_upgrades_cost.items():
            q = await session.execute(select(CastleWorkers).filter(CastleWorkers.castle_id == int(castle_id)),
                                      CastleWorkers.worker_id == worker_id)
            castle_worker = q.scalar_one_or_none()
            if castle_worker.value_amount < cost:
                await callback_query.message.answer(f'به اندازه کافی ندارید {castle_worker.worker.name} شما')
                await state.clear()
                await callback_query.message.delete()
                await session.rollback()
                return
            castle_worker.value_amount -= int(cost)
        q = await session.execute(select(CastleWorkShop).filter(CastleWorkShop.castle_id == castle_id))
        castle_workshop = q.scalar_one_or_none()
        castle_workshop.level += 1
        await session.commit()
        await callback_query.message.answer('کارگاه ادوات با موفقیت اپدیت شد')
        await callback_query.message.delete()


@router.callback_query(PlayerPanelStates.update_port)
async def perform_up_port(callback_query: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback_query.data == 'accept_upgrade_port':
        data = await state.get_data()
        castle_id = data['castle_id']
        upgrade_cost = data['upgrade_cost']
        try:
            worker_upgrades_cost = data['worker_upgrade_cost']
        except KeyError:
            worker_upgrades_cost = {}
        for item_id, cost in upgrade_cost.items():
            q = await session.execute(
                select(CastleItems).filter(CastleItems.castle_id == int(castle_id), CastleItems.item_id == item_id))

            castle_item = q.scalar_one_or_none()
            if castle_item.value_amount < cost:
                await callback_query.message.answer(f'به اندازه کافی ندارید {castle_item.item.name} شما')
                await state.clear()
                await callback_query.message.delete()
                await session.rollback()
                return
            castle_item.value_amount -= int(cost)
        for worker_id, cost in worker_upgrades_cost.items():
            q = await session.execute(select(CastleWorkers).filter(CastleWorkers.castle_id == int(castle_id)),
                                      CastleWorkers.worker_id == worker_id)
            castle_worker = q.scalar_one_or_none()
            if castle_worker.value_amount < cost:
                await callback_query.message.answer(f'به اندازه کافی ندارید {castle_worker.worker.name} شما')
                await state.clear()
                await callback_query.message.delete()
                await session.rollback()
                return
            castle_worker.value_amount -= int(cost)
        q = await session.execute(select(CastlePort).filter(CastlePort.castle_id == castle_id))
        castle_port = q.scalar_one_or_none()
        castle_port.level += 1
        await session.commit()
        await callback_query.message.answer(' بندر با موفقیت اپدیت شد')
        await callback_query.message.delete()
