from typing import List

from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from pyexpat.errors import messages
from sqlalchemy import select, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from services.my_services import castle_upgrade_relation_with_items
from .game_panel import gm_panel
from .states import CastlePanelStates
from app.bot_db.db import async_session_maker
from app.filters import IsAdmin
from ...bot_db.models import Realm, Castle, CastleItems, Item, Worker, CastleWorkers, Soldier, CastleSoldiers, Building, \
    CastleBuildings, Camp, CastleCamps, CastleUpgradeCost, CastleUpgradeWorkerCost, CastleLimitationCamp, \
    CastleLimitationBuilding, Lord, Boat, CastleBoat, WarTool, CastleWarTool, CastleWorkShop, CastlePort
import json

router = Router()


@router.message(lambda message: message.text == '|🏰|- مدیریت قلعه ها', IsAdmin(async_session_maker=async_session_maker))
async def castle_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='🕍 افزودن/حذف قلعه')],
        [types.KeyboardButton(text='🏰 ادیت قلعه های موجود.')],
        [types.KeyboardButton(text='🏯 افزودن لول قلعه')],
        [types.KeyboardButton(text='🌉 افزودن محدودیت برای قلعه')],
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.reply('🏰 به پنل مدیریت قلعه ها خوش امدید. بخش مدنظر خود را انتخاب کنید.', reply_markup=reply_markup)
    await state.set_state(CastlePanelStates.enter_castle_panel)


@router.message(CastlePanelStates.enter_castle_panel)
async def go_to_castle_desired_panel(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await gm_panel(message, state)
        return
    elif message.text == '🕍 افزودن/حذف قلعه':
        buttons = [
            [types.KeyboardButton(text='🏰 ساخت قلعه جدید')],
            [types.KeyboardButton(text='‼️ حذف قلعه')],
            [types.KeyboardButton(text='🔙')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.reply('📌 بخش مدنظر خود را انتخاب کنید.', reply_markup=reply_markup)
        await state.set_state(CastlePanelStates.castle_creation_panel)
        return
    elif message.text == '🏰 ادیت قلعه های موجود.':
        q = await session.execute(select(Castle))
        castles = q.unique().scalars().all()
        buttons = [
            [types.KeyboardButton(text=f'{castle.castle_name}')] for castle in castles
        ]
        buttons.append([types.KeyboardButton(text='🔙')])
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.answer('📌 قصد تغییر کدام قلعه را دارید؟', reply_markup=reply_markup)
        await state.set_state(CastlePanelStates.choose_castle_to_change)
    elif message.text == '🏯 افزودن لول قلعه':
        adding_level = 2
        q = await session.execute(select(CastleUpgradeCost))
        castle_upgrade_c: List[CastleUpgradeCost] = q.scalars().all()
        ordered = sorted(castle_upgrade_c, key=lambda c: c.castle_level, reverse=True)
        try:
            current_level = ordered[0]
            if current_level:
                adding_level = current_level.castle_level + 1
        except IndexError:
            adding_level = 2
        await state.update_data(level=adding_level)
        await message.reply(
            f'🏰 شما درحال اضافه کردن لول جدید قلعه هستید. با استفاده از فرم زیر هزینه ارتقای لول {adding_level} را وارد کنید')
        q_items = await session.execute(select(Item))
        items = q_items.scalars().all()
        items_text = [f'{item.emoji} {item.name}: 0' for item in items]
        q_workers = await session.execute(select(Worker))
        workers = q_workers.scalars().all()
        workers_text = [f'{worker.emoji} {worker.name}: 0' for worker in workers]
        formatted_items_text = '\n'.join(items_text) + '\n' + "\n".join(workers_text)
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.answer(formatted_items_text, reply_markup=reply_markup)
        await state.set_state(CastlePanelStates.make_new_castle_level)

    elif message.text == '🌉 افزودن محدودیت برای قلعه':
        q = await session.execute(select(Building))
        buildings = q.scalars().all()
        q2 = await session.execute(select(Camp))
        camps = q2.scalars().all()
        buttons = [
            [types.KeyboardButton(text=f'|{building.emoji}|- {building.name}')] for building in buildings
        ]
        for camp in camps:
            buttons.append([types.KeyboardButton(text=f'|{camp.emoji}|- {camp.name}')])
        buttons.append([types.KeyboardButton(text='🔙')])
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.answer(
            '📌 برای کدام ساختمان قصد ست کردن محدودیت دارید. لطفا این کار را بعد از ساختن تمامی لول های قلعه انجام دهید.',
            reply_markup=reply_markup)
        await state.set_state(CastlePanelStates.waiting_for_building_choose_set_limit)


@router.message(CastlePanelStates.choose_castle_to_change)
async def choose_field_of_castle_change(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    castle_name = message.text
    await state.update_data(castle_name=castle_name)
    buttons = [
        [types.KeyboardButton(text='تغییر گروه قلعه')],
        [types.KeyboardButton(text='تغییر لرد قلعه')],
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(resize_keyboard=True, selective=True, keyboard=buttons)
    await message.answer(f'📌 قصد تغییر کدام بخش را برای {castle_name} دارید', reply_markup=reply_markup)
    await state.set_state(CastlePanelStates.choose_castle_field_of_alter)


@router.message(CastlePanelStates.choose_castle_field_of_alter)
async def ask_for_info_castle_change(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    elif message.text == 'تغییر گروه قلعه':
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.answer('📌 گروه جدید قلعه را وارد کنید', reply_markup=reply_markup)
        await state.set_state(CastlePanelStates.waiting_for_chat_id_alter)
    elif message.text == 'تغییر لرد قلعه':
        q = await session.execute(select(Lord))
        lords = q.scalars().all()
        buttons = [
            [types.KeyboardButton(text=lord.name)] for lord in lords
        ]
        buttons.append([types.KeyboardButton(text='🔙')])
        reply_markup = types.ReplyKeyboardMarkup(resize_keyboard=True, selective=True, keyboard=buttons)
        await message.answer('📌 میخواهید این قلعه به کدام لرد متعلق  باشد؟', reply_markup=reply_markup)
        await state.set_state(CastlePanelStates.waiting_for_lord_alter)
    else:
        await castle_panel(message, state)


@router.message(CastlePanelStates.waiting_for_lord_alter)
async def set_new_lord(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    lord_name = message.text
    q = await session.execute(select(Lord).filter(Lord.name == lord_name))
    lord = q.scalar_one_or_none()
    if lord:
        data = await state.get_data()
        castle_name = data['castle_name']
        q = await session.execute(select(Castle).filter(Castle.castle_name == castle_name))
        castle = q.unique().scalar_one_or_none()
        castle.lord_id = lord.id
        await session.commit()
        await message.answer('ست شد.')
    await castle_panel(message, state)


@router.message(CastlePanelStates.waiting_for_chat_id_alter)
async def set_new_chat_id(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    chat_id = message.text
    data = await state.get_data()
    castle_name = data['castle_name']
    q = await session.execute(select(Castle).filter(Castle.castle_name == castle_name))
    castle = q.unique().scalar_one_or_none()
    if castle:
        castle.chat_id = chat_id
        await session.commit()
        await message.answer('ایدی گروه با موفقیت ست شد')
    await castle_panel(message, state)


@router.message(CastlePanelStates.waiting_for_building_choose_set_limit)
async def ask_for_building_limitation(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    building_name = message.text.split('-')[1].strip()
    await state.update_data(building_name=building_name)
    await message.answer(f"""از فرم زیر برای وارد کردن محدودیت های {building_name} استفاده کنید. 
توجه داشته باشید که جلوی هر لول قلعه حداکثر لول این ساختمان را قرار دهید.""")
    q = await session.execute(select(CastleUpgradeCost))
    castle_upgrade_c: List[CastleUpgradeCost] = q.scalars().all()
    ordered = sorted(castle_upgrade_c, key=lambda c: c.castle_level, reverse=True)
    current_level = ordered[0].castle_level
    l_limit_message = []
    for i in range(1, current_level + 1):
        l_limit_message.append(f'{i}: 0')
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    limit_message = '\n'.join(l_limit_message)
    await message.answer(limit_message, reply_markup=reply_markup)
    await state.set_state(CastlePanelStates.waiting_for_limit_message)


@router.message(CastlePanelStates.waiting_for_limit_message)
async def set_limitation(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    data = await state.get_data()
    building_name = data['building_name']
    form = message.text
    try:
        l_form = form.split('\n')
        limitation_dict = {}
        for limit in l_form:
            castle_level = int(limit.split(':')[0])
            max_level = int(limit.split(':')[1])
            limitation_dict[castle_level] = max_level
        q = await session.execute(select(Building.id).filter(Building.name == building_name))
        building_id = q.scalar_one_or_none()
        json_limit_dict = json.dumps(limitation_dict)
        if building_id:
            query = await session.execute(
                select(CastleLimitationBuilding).filter(CastleLimitationBuilding.building_id == building_id))
            current_building_limitation = query.scalar_one_or_none()
            if current_building_limitation:
                await session.delete(current_building_limitation)
                await session.commit()
                await message.answer('محدودیت قبلی حذف شد.')
            bld_lmt = CastleLimitationBuilding(building_id=building_id, building_limitation=json_limit_dict)
            session.add(bld_lmt)
        else:

            q = await session.execute(select(Camp.id).filter(Camp.name == building_name))
            building_id = q.scalar_one_or_none()
            query = await session.execute(
                select(CastleLimitationCamp).filter(CastleLimitationCamp.camp_id == building_id))
            current_camp_limitation = query.scalar_one_or_none()
            if current_camp_limitation:
                await session.delete(current_camp_limitation)
                await session.commit()
                await message.answer('محدودیت قبلی حذف شد.')
            if building_id:
                camp_limit = CastleLimitationCamp(camp_id=building_id, camp_limitation=json_limit_dict)
                session.add(camp_limit)
            else:
                await message.answer('ساختمان انتخاب شده وجود ندارد. خواهشا از دکمه ها استفاده کنید.')
                await castle_panel(message, state)
                return
        await session.commit()
        await message.answer(f'✅ محدودیت جدید برای {building_name} با موفقیت ساخته شد.')
    except (IndexError, ValueError):
        await message.answer('❌ از فرم به درستی استفاده کنید.')
    await castle_panel(message, state)
    return


@router.message(CastlePanelStates.make_new_castle_level)
async def check_castle_level_upgrade_costs(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    form = message.text
    l_form = form.split('\n')
    relation_with_items, relation_with_workers = await castle_upgrade_relation_with_items(l_form, message=message,
                                                                                          state=state, session=session,
                                                                                          func=castle_panel)
    try:
        data = await state.get_data()
        level = data['level']
        relation_with_items_json = json.dumps(relation_with_items)
        relation_with_workers_json = json.dumps(relation_with_workers)
        castle_upgrade_cost_items = CastleUpgradeCost(castle_level=level, upgrade_cost=relation_with_items_json)
        session.add(castle_upgrade_cost_items)
        castle_upgrade_cost_workers = CastleUpgradeWorkerCost(castle_level=level,
                                                              upgrade_worker_cost=relation_with_workers_json)
        session.add(castle_upgrade_cost_workers)
        await session.commit()
        await message.answer('✅ لول قلعه با موفقیت اضافه شد.')
        await castle_panel(message, state)
    except Exception as error:
        print(error)


@router.message(CastlePanelStates.castle_creation_panel)
async def create_or_remove_castle_panel(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    elif message.text == '🏰 ساخت قلعه جدید':
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.reply(
            'شما درحال ساخت قلعه جدیدی برای بازی هستید. از فرم زیر برای وارد کردن اطلاعات اولیه قلعه استفاده کنید')
        await message.answer("""
        🏯 نام قلعه: dragonstone
        🐉 نام خاندان : targerian
        """, reply_markup=reply_markup)
        await state.set_state(CastlePanelStates.get_castle_basic_info)
    elif message.text == '‼️ حذف قلعه':
        q = await session.execute(select(Castle))
        castles = q.unique().scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=castle.castle_name, callback_data=f'{castle.id}')] for castle in castles
        ]
        buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='cancel_castle_remove')])
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await message.answer('قصد حذف کدام قلعه را داربد؟ ⁉️', reply_markup=reply_markup)
        await state.set_state(CastlePanelStates.choose_castle_for_delete)
    else:
        await gm_panel(message, state)


@router.callback_query(CastlePanelStates.choose_castle_for_delete)
async def get_castle_to_remove(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'cancel_castle_remove':
        await callback.message.delete()
        await castle_panel(callback.message, state)
        return
    castle_id = callback.data
    await state.update_data(castle_id=castle_id)
    buttons = [
        [types.InlineKeyboardButton(text='✅', callback_data='confirm_castle_delete')],
        [types.InlineKeyboardButton(text='❌', callback_data='cancel_castle_removal')]
    ]
    await callback.message.edit_text('⁉️ ایا حذف این قلعه را تایید میکنید؟',
                                     reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
    await state.set_state(CastlePanelStates.ask_confirm_castle_for_delete)


@router.callback_query(CastlePanelStates.ask_confirm_castle_for_delete)
async def perform_castle_removal(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'confirm_castle_delete':
        data = await state.get_data()
        castle_id = data['castle_id']
        q = await session.execute(select(Castle).filter(Castle.id == castle_id))
        castle = q.unique().scalar_one_or_none()
        q = await session.execute(select(CastleBuildings).filter(CastleBuildings.castle_id == castle.id))
        buildings = q.scalars().all()
        for building in buildings:
            await session.delete(building)
        await session.delete(castle)
        await session.commit()
        await callback.message.edit_text('✅ قلعه با موفقیت حذف شد')
        await session.close()
        await castle_panel(callback.message, state)
    else:
        await callback.message.delete()
    await castle_panel(callback.message, state)


@router.message(CastlePanelStates.get_castle_basic_info)
async def check_castle_basic_info(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    form = message.text
    try:
        l_form = form.split('\n')
        castle_name = l_form[0].split(':')[1].strip()
        house_name = l_form[1].split(':')[1].strip()
        await state.update_data(castle_name=castle_name, house_name=house_name)
        q = await session.execute(select(Realm))
        realms = q.scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=f'{realm.emoji} {realm.name}', callback_data=f'{realm.id}:{realm.name}')]
            for realm in
            realms
        ]
        buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='back_from_castle_creation')])
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await message.answer('📌 این قلعه در کدام اقلیم قرار دارد؟', reply_markup=reply_markup)
        await state.set_state(CastlePanelStates.get_castle_realm_state)
    except (IndexError, KeyError):
        await message.answer('❌ لطفا از فرم به درستی استفاده کنید')
        await castle_panel(message, state)


@router.callback_query(CastlePanelStates.get_castle_realm_state)
async def check_castle_realm_ask_for_chat_id(call_back: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if call_back.data == 'back_from_castle_creation':
        await castle_panel(call_back.message, state)
        await call_back.message.delete()
        return
    realm_id, realm_name = call_back.data.split(':')
    await state.update_data(realm_id=realm_id, realm_name=realm_name)
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await call_back.message.answer(
        '📌   درصورتی که ایدی گروه را ندارید ربات را در ان گپ ادد کنید و سپس دستور /id را درانجا ارسال کنید .حال لطفا ایدی عددی گروهی که مقر این خاندان میباشد را وارد کنید ',
        reply_markup=reply_markup)
    await state.set_state(CastlePanelStates.waiting_for_castle_chat_id)


@router.message(CastlePanelStates.waiting_for_castle_chat_id)
async def check_chat_id_ask_for_castle_confirmation(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await castle_panel(message, state)
        return
    chat_id = message.text
    await state.update_data(chat_id=chat_id)
    buttons = [
        [types.KeyboardButton(text='✅')],
        [types.KeyboardButton(text='❌')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer('؟ایا از ساخت این قلعه اطمینان دارید', reply_markup=reply_markup)
    await state.set_state(CastlePanelStates.ask_for_castle_creation_confirmation)


@router.message(CastlePanelStates.ask_for_castle_creation_confirmation)
async def create_castle_handler(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '❌':
        await message.answer('❌ ساخت قلعه لغو شد')
        await castle_panel(message, state)
        return
    elif message.text == '✅':
        data = await state.get_data()
        castle_name = data['castle_name']
        house_name = data['house_name']
        realm_id = data['realm_id']
        realm_name = data['realm_name']
        chat_id = data['chat_id']

        try:
            new_castle = Castle(castle_name=castle_name, house_name=house_name, realm_id=realm_id, chat_id=chat_id)
            session.add(new_castle)
            await session.commit()
        except IntegrityError:
            await message.answer('❌ شما از نام تکراری برای ساخت قلعه استفاده کرده اید,ساخت قلعه لغو شد.')
            await castle_panel(message, state)
            return
        castle_id = new_castle.id
        items_q = await session.execute(select(Item).order_by(Item.id))
        items = items_q.scalars().all()
        for item in items:
            try:
                castle_item = CastleItems(castle_id=castle_id, item_id=item.id,
                                          value_amount=int(item.default_value))
                session.add(castle_item)
                await session.commit()
            except IntegrityError:
                continue
        workers_q = await session.execute(select(Worker).order_by(Worker.id))
        workers = workers_q.scalars().all()
        for worker in workers:
            try:
                castle_worker = CastleWorkers(castle_id=int(castle_id), worker_id=int(worker.id),
                                              value_amount=int(worker.default_value))
                session.add(castle_worker)
                await session.commit()
            except IntegrityError:
                continue
        soldiers_q = await session.execute(select(Soldier).order_by(Soldier.id))
        soldiers = soldiers_q.scalars().all()
        for soldier in soldiers:
            try:
                castle_soldier = CastleSoldiers(castle_id=int(castle_id), soldier_id=int(soldier.id),
                                                value_amount=int(soldier.default_value))
                session.add(castle_soldier)
                await session.commit()
            except IntegrityError:
                continue
        buildings_q = await session.execute(select(Building).filter(or_(
            Building.realm == 'general',
            Building.realm == realm_name
        )).order_by(Building.id))
        buildings = buildings_q.scalars().all()
        for building in buildings:
            castle_building = CastleBuildings(castle_id=castle_id, building_id=building.id,
                                              level_building=building.default_level)
            session.add(castle_building)
            await session.commit()
        camps_q = await session.execute(select(Camp).filter(or_(
            Camp.realm == 'general',
            Camp.realm == realm_name
        )).order_by(Camp.id))
        camps = camps_q.scalars().all()
        for camp in camps:
            castle_camp = CastleCamps(castle_id=castle_id, camp_id=camp.id, level_camp=camp.default_level)
            session.add(castle_camp)
            await session.commit()
        q = await session.execute(select(Boat))
        boats = q.scalars().all()
        for boat in boats:
            castle_boat = CastleBoat(castle_id=castle_id, boat_id=boat.id,amount=boat.default_amount)
            session.add(castle_boat)
        q = await session.execute(select(WarTool))
        wartools = q.scalars().all()
        for wartool in wartools:
            castle_wartool = CastleWarTool(castle_id=castle_id, wartool_id=wartool.id,amount=wartool.default_amount)
            session.add(castle_wartool)
        workshop = CastleWorkShop(castle_id=castle_id,level=0)
        session.add(workshop)
        port = CastlePort(castle_id=castle_id,level=0)
        session.add(port)
        await session.commit()
        await message.answer('✅قلعه جدید با موفقیت ساخته شد.')
        await castle_panel(message, state)
