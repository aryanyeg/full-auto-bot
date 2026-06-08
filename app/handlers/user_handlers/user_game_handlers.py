import json
import logging
from typing import List

from sqlalchemy.orm import load_only, joinedload, selectinload, noload

from services.my_services import show_asset, can_procced_camp_up_supplies
from aiogram import types, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.bot_db.db import async_session_maker
from app.bot_db.models import Settings, Castle, User, Lord, Realm, CastleItems, Item, Building, CastleBuildings, \
    BuildingCreationCost, BuildingUpdateCost, BuildingCreationWorker, BuildingUpdateWorker, Camp, CastleCamps, \
    CampCreationCost, CampUpdateCost, CastleLimitationBuilding, CastleLimitationCamp, CastleUpgradeCost, \
    CastleUpgradeWorkerCost, Worker, CastleWorkers
from app.filters import IsActiveFilter, IsAdmin
from app.handlers.user_handlers.states import PlayerPanelStates, TwitterStates
from bot_instance import bot
from services.my_services import get_user, check_building_up_supplies

router = Router()


@router.message(Command('panel'), IsActiveFilter(async_session_maker=async_session_maker))
async def player_panel(message: types.Message, state: FSMContext, session: AsyncSession):
    await state.clear()
    user = await get_user(session=session, user_telegram_id=message.from_user.id)
    if not user:
        new_user = User(telegram_id=message.from_user.id)
        session.add(new_user)
        await session.commit()
        logging.info(msg=f'new user added {message.from_user.id}')
    if message.chat.type in ['group', 'supergroup']:
        chat_id = message.chat.id
        q = await session.execute(
            select(Castle)
            .options(
                load_only(Castle.id, Castle.chat_id, Castle.castle_name, Castle.level, Castle.lord_id),
                joinedload(Castle.realm).load_only(Realm.name, Realm.emoji),
                joinedload(Castle.lord).load_only(Lord.id, Lord.name),
                noload(Castle.castle_camps),
                noload(Castle.castle_soldiers),
                noload(Castle.castle_items),
                noload(Castle.castle_buildings),
                noload(Castle.castle_workers)
            ).filter(Castle.chat_id == chat_id))
        castle = q.unique().scalar_one_or_none()
        try:
            castle_id = castle.id
        except AttributeError:
            return
        if castle_id:
            await state.update_data(castle_id=castle_id, castle_name=castle.castle_name, chat_id=castle.chat_id,
                                    castle_level=castle.level, castle_realm=castle.realm.name,lord_name = castle.lord.name)
            if castle.lord_id:
                inline_buttons = [
                    [types.InlineKeyboardButton(text='💰 فعالیت اقتصادی', callback_data='economy_player_panel')],
                    [types.InlineKeyboardButton(text='⛺️ فعالیت نظامی', callback_data='war_player_panel')],
                    [types.InlineKeyboardButton(text='🕊 توییتر', callback_data='send_twitt')]
                ]
                keyboard = types.InlineKeyboardMarkup(inline_keyboard=inline_buttons)
                q = await session.execute(select(Settings.start_message))
                start_message = q.scalar_one_or_none()
                if start_message is None:
                    await message.answer('سرورم فعالیت مدنظر خود را انتخاب کنید . 📌', reply_markup=keyboard)
                else:
                    await message.answer(start_message, reply_markup=keyboard)
                await state.set_state(PlayerPanelStates.choose_main_field)
            else:
                await message.answer(' لطفا نام لرد این قلعه را وارد کنید سرورم ⚡️')
                user_telegram_id = message.from_user.id
                q = await session.execute(select(User).filter(User.telegram_id == user_telegram_id))
                user = q.scalar_one_or_none()
                await state.update_data(user_id=user.id)
                user.is_active = False
                await session.commit()
                await state.set_state(PlayerPanelStates.enter_lord_name)


@router.message(lambda message: message.text == 'پنل', IsActiveFilter(async_session_maker=async_session_maker))
async def pl_panel_2(message: types.Message, state: FSMContext, session: AsyncSession):
    await player_panel(message, state, session)


@router.message(PlayerPanelStates.enter_lord_name)
async def ask_for_admin_confirm_lord_name(message: types.Message, state: FSMContext, session: AsyncSession):
    await message.answer('نام انتخابی شما برای تایید به ادامین ارسال شد.')
    lord_name = message.text
    q = await session.execute(select(Settings.logging_channel_id))
    logging_channel_id = q.scalar_one_or_none()
    data = await state.get_data()
    castle_name = data['castle_name']
    castle_id = data['castle_id']
    user_id = data['user_id']
    try:
        inline_buttons = [
            [types.InlineKeyboardButton(text='yes',
                                        callback_data=f'accept_lord_name:{lord_name}:{castle_id}:{user_id}:{message.chat.id}')],
            [types.InlineKeyboardButton(text='no',
                                        callback_data=f'reject_lord_name:{castle_id}:{user_id}:{message.chat.id}')]
        ]
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=inline_buttons)
        await bot.send_message(chat_id=int(logging_channel_id),
                               text=f'do you confirm name {lord_name} for {castle_name}?', reply_markup=keyboard)
        await state.update_data(lord_name=lord_name)
        await state.set_state(PlayerPanelStates.wait_for_confirm_lord_name)
    except Exception as e:
        logging.error(msg=f'error occured {e}')


@router.callback_query(lambda callback: callback.data.startswith('accept_lord_name'),
                       IsAdmin(async_session_maker=async_session_maker))
async def perform_lord_set(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = callback.data.split(':')
    lord_name = data[1]
    user_id = int(data[3])
    chat_id = data[4]
    q = await session.execute(select(Castle).filter(Castle.chat_id == chat_id))
    castle = q.unique().scalar_one_or_none()
    q = await session.execute(select(Lord).filter(Lord.name == lord_name))
    existing_lord = q.scalar_one_or_none()
    if existing_lord:
        await bot.send_message(chat_id=int(chat_id),
                               text='نامی که شما انتخاب کرده بودید تکراری میباشد نام دیگری را انتخاب کنید')
        await callback.message.delete()
    else:
        new_lord = Lord(name=lord_name, user_id=user_id, level=1)
        session.add(new_lord)
        await session.commit()
        castle.lord_id = new_lord.id
        await session.commit()
        await bot.send_message(chat_id=int(chat_id), text=f'نام {lord_name} با موفقیت برای شما ست شد.')
        await callback.message.edit_text(f' {lord_name} for {castle.castle_name} set')
    q = await session.execute(select(User).filter(User.id == user_id))
    user = q.scalar_one_or_none()
    user.is_active = True
    await session.commit()


@router.callback_query(lambda callback: callback.data.startswith('reject_lord_name'),
                       IsAdmin(async_session_maker=async_session_maker))
async def reject_lrd_set(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = callback.data.split(':')
    lord_name = data[1]
    user_id = int(data[2])
    chat_id = data[3]
    q = await session.execute(select(Castle).filter(Castle.chat_id == chat_id))
    castle = q.unique().scalar_one_or_none()
    await callback.message.edit_text(f'{lord_name} for {castle.castle_name} set cancelled.')
    q = await session.execute(select(User).filter(User.id == user_id))
    user = q.scalar_one_or_none()
    user.is_active = True
    await session.commit()
    await bot.send_message(chat_id=int(chat_id), text='ادمین نام انتخابی شمارا قبول نکرد')


@router.callback_query(PlayerPanelStates.choose_main_field)
async def go_to_player_sub_panels(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'economy_player_panel':
        buttons = [
            [types.InlineKeyboardButton(text='🪙 مشاهده دارایی', callback_data='player_see_asset')],
            [types.InlineKeyboardButton(text='⚒️ ارتقا', callback_data='player_up')],
            [types.InlineKeyboardButton(text='📦 تجارت', callback_data='player_trade')],
            [types.InlineKeyboardButton(text='🏰 ارتقای قلعه', callback_data='castle_upp')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_player_panel')],
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback.message.edit_text('🤴🏼 فعالیت اقتصادی مدنظر خود را انتخاب کنید سرورم', reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.enter_economy_panel)
    elif callback.data == 'war_player_panel':
        buttons = [
            [types.InlineKeyboardButton(text='⚙️ ساخت ادوات', callback_data='war_tool_panel')],
            [types.InlineKeyboardButton(text='⛵️ کشتی سازی', callback_data='ship_panel')],
            [types.InlineKeyboardButton(text='🪖  لشکرکشی', callback_data='send_move_command')],
            [types.InlineKeyboardButton(text='🔔 دستور محاصره', callback_data='send_siege_command')],
            [types.InlineKeyboardButton(text='☠️ دستور حمله', callback_data='send_attack_command')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_player_panel_from_www')],
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback.message.edit_text('🤴🏼 سرورم فعالیت نظامی مدنظر خود را انتخاب کنید', reply_markup=reply_markup)
        await state.set_state(PlayerPanelStates.enter_war_panel)
    elif callback.data == 'send_twitt':
        try:
            await callback.message.answer('[🕊]-به توییتر خوش آمدید، جهت شروع توییت خود را ارسال کنید.')
            await state.update_data(username=callback.from_user.username, name=callback.from_user.first_name,
                                    user_id=callback.from_user.id)
            await state.set_state(TwitterStates.send_twitt_state)
        except Exception as err:
            logging.error(err)



@router.callback_query(PlayerPanelStates.enter_economy_panel)
async def economy_panel_handler(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    castle_id = data['castle_id']
    castle_level = data['castle_level']
    if callback.data == 'player_see_asset':
        await show_asset(castle_id=castle_id, message=callback.message, state=state, session=session)
    elif callback.data == 'player_trade':
        q = await session.execute(select(Realm))
        realms = q.scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=f'|{realm.emoji}|- {realm.name}', callback_data=f'{realm.name}')] for realm
            in realms
        ]
        buttons.append(
            [types.InlineKeyboardButton(text='🔙', callback_data='cancel_trade_1')]
        )
        await callback.message.answer('⚖️ با کدام قلعه قصد تجارت دارید؟',
                                      reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
        await callback.message.delete()
        await state.set_state(PlayerPanelStates.choose_realm_trade)
    elif callback.data == 'player_up':
        q = await session.execute(
            select(Castle)
            .options(
                load_only(Castle.id, Castle.level),
                selectinload(Castle.castle_buildings).options(
                    load_only(CastleBuildings.building_id, CastleBuildings.level_building),
                    joinedload(CastleBuildings.building).options(
                        load_only(Building.name, Building.emoji, Building.verbose_name))),
                selectinload(Castle.castle_camps).options(
                    load_only(CastleCamps.camp_id, CastleCamps.level_camp),
                    joinedload(CastleCamps.camp).options(
                        load_only(Camp.name, Camp.emoji, Camp.verbose_name))), noload(Castle.castle_workshop),
                noload(Castle.castle_workers), noload(Castle.castle_soldiers), noload(Castle.castle_port),
                noload(Castle.castle_wartools), noload(Castle.castle_items)).filter(Castle.id == castle_id))
        castle = q.unique().scalar_one_or_none()
        castle_buildings = castle.castle_buildings
        castle_camps = castle.castle_camps
        buttons = [
            [types.InlineKeyboardButton(text=f'{castle_building.building.emoji} {castle_building.building.name}',
                                        callback_data=castle_building.building.name)] for castle_building in
            castle_buildings
        ]
        camp_buttons = [
            [types.InlineKeyboardButton(text=f'{castle_camp.camp.emoji} {castle_camp.camp.name}',
                                        callback_data=f'{castle_camp.camp.name}')] for castle_camp in castle_camps
        ]
        buttons.extend(camp_buttons)
        buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='back_to_player_panel_from_up')])
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback.message.answer('🏦 قصد ارتقای کدام ساختمان  را دارید؟', reply_markup=reply_markup)
        await callback.message.delete()
        await state.set_state(PlayerPanelStates.choose_building_to_up)
    elif callback.data == 'castle_upp':
        q = await session.execute(select(CastleUpgradeCost).filter(CastleUpgradeCost.castle_level == castle_level + 1))
        castle_upgrades = q.scalar_one_or_none()
        if castle_upgrades:
            items_update_cost = json.loads(castle_upgrades.upgrade_cost)
            l_cost = []
            for item_id, cost in items_update_cost.items():
                q = await session.execute(select(Item).filter(Item.id == item_id))
                item = q.scalar_one_or_none()
                l_cost.append(f'{item.name}: {cost}')
            l_worker_cost = []
            q = await session.execute(
                select(CastleUpgradeWorkerCost).filter(CastleUpgradeWorkerCost.castle_level == castle_level + 1))
            castle_worker_cost = q.scalar_one_or_none()
            castle_worker_upgrades = json.loads(
                castle_worker_cost.upgrade_worker_cost) if castle_worker_cost.upgrade_worker_cost else {}
            if castle_worker_upgrades:
                for worker_id, cost in castle_worker_upgrades.items():
                    q = await session.execute(select(Worker).filter(Worker.id == worker_id))
                    worker = q.scalar_one_or_none()
                    l_worker_cost.append(f'{worker.name}: {cost}')
            form = f'{"\n".join(l_cost)} \n {"\n".join(l_worker_cost)}'
            await state.update_data(form=form)
            buttons = [
                [types.InlineKeyboardButton(text='✅',
                                            callback_data=f'perform_castle_up')],
                [types.InlineKeyboardButton(text='❌', callback_data=f'cancel_castle_up')],
            ]
            reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
            await callback.message.edit_text(
                f'هزینه ازتقای قلعه به لول {castle_level + 1} : \n{form} \n ایا تایید میکنید؟',
                reply_markup=reply_markup)
            await state.set_state(PlayerPanelStates.castle_up_level)
        else:
            await callback.message.edit_text(f'شما به لول پایانی قلعه رسیدید.')
    else:
        inline_buttons = [
            [types.InlineKeyboardButton(text='💰 فعالیت اقتصادی', callback_data='economy_player_panel')],
            [types.InlineKeyboardButton(text='⛺️ فعالیت نظامی', callback_data='war_player_panel')],
            [types.InlineKeyboardButton(text='🕊 توییتر', callback_data='send_twitt')]
        ]
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=inline_buttons)
        q = await session.execute(select(Settings.start_message))
        start_message = q.scalar_one_or_none()
        if start_message is None:
            await callback.message.answer('سرورم فعالیت مدنظر خود را انتخاب کنید . 📌', reply_markup=keyboard)
            await callback.message.delete()
        else:
            await callback.message.answer(start_message, reply_markup=keyboard)
            await callback.message.delete()
        await state.set_state(PlayerPanelStates.choose_main_field)


@router.callback_query(PlayerPanelStates.castle_up_level)
async def perform_castle_levelup(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'perform_castle_up':
        data = await state.get_data()
        castle_id = data['castle_id']
        q = await session.execute(select(Castle).filter(Castle.id == castle_id).options(noload(Castle.castle_camps),
                                                                                        noload(Castle.castle_items),
                                                                                        noload(Castle.castle_buildings),
                                                                                        noload(Castle.castle_soldiers),
                                                                                        noload(
                                                                                            Castle.castle_workers),
                                                                                        noload(Castle.lord),
                                                                                        noload(Castle.realm)))
        castle = q.scalar_one_or_none()
        form = data['form']
        dict_consume = {}
        for info in form.split('\n'):
            item_name, cost = info.split(':')
            item_name = item_name.strip()
            dict_consume[item_name] = int(cost)
        for item_name, cost in dict_consume.items():
            q = await session.execute(select(Item.id).filter(Item.name == item_name))
            item_id = q.scalar_one_or_none()
            if item_id:
                q = await session.execute(select(CastleItems).filter(CastleItems.item_id == item_id,
                                                                     CastleItems.castle_id == castle_id).options(
                    noload(CastleItems.castle), noload(CastleItems.item)))
                castle_item = q.scalar_one_or_none()
                if castle_item.value_amount < cost:
                    await callback.message.answer('شما به اندازه کافی منابع ندارید.')
                    await callback.message.delete()
                    await session.rollback()
                    await state.clear()
                    return
                castle_item.value_amount -= cost
            else:
                q = await session.execute(select(Worker.id).filter(Worker.name == item_name))
                worker_id = q.scalar_one_or_none()
                q = await session.execute(select(CastleWorkers).filter(CastleWorkers.worker_id == worker_id,
                                                                       CastleWorkers.castle_id == castle_id))
                castle_worker = q.scalar_one_or_none()
                if castle_worker.value_amount < cost:
                    await callback.message.answer('شما به اندازه کافی منابع ندارید.')
                    await callback.message.delete()
                    await session.rollback()
                    await state.clear()
                    return
                castle_worker.value_amount -= cost
        castle.level += 1
        await session.commit()
        await callback.message.answer('قلعه با موفقیت اپدیت شد.')
    else:
        await callback.message.delete()
        await state.clear()


@router.callback_query(PlayerPanelStates.choose_building_to_up)
async def ask_for_amount_update_building(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'back_to_player_panel_from_up':
        buttons = [
            [types.InlineKeyboardButton(text='🪙 مشاهده دارایی', callback_data='player_see_asset')],
            [types.InlineKeyboardButton(text='⚒️ ارتقا', callback_data='player_up')],
            [types.InlineKeyboardButton(text='📦 تجارت', callback_data='player_trade')],
            [types.InlineKeyboardButton(text='🏰 ارتقای قلعه', callback_data='castle_upp')],
            [types.InlineKeyboardButton(text='🔙', callback_data='back_to_player_panel')],
        ]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback.message.answer('🤴🏼 فعالیت اقتصادی مدنظر خود را انتخاب کنید سرورم', reply_markup=reply_markup)
        await callback.message.delete()
        await state.set_state(PlayerPanelStates.enter_economy_panel)
    building_or_camp_name = callback.data
    data = await state.get_data()
    castle_id = data['castle_id']
    q = await session.execute(
        select(Building)
        .options(
            load_only(Building.id, Building.name, Building.verbose_name, Building.emoji),
            selectinload(Building.creation_costs).options(
                load_only(BuildingCreationCost.item_id, BuildingCreationCost.amount),
                joinedload(BuildingCreationCost.item).load_only(Item.name, Item.emoji),
                noload(BuildingCreationCost.building)
            ),
            selectinload(Building.update_costs).options(
                load_only(BuildingUpdateCost.item_id, BuildingUpdateCost.amount),
                joinedload(BuildingUpdateCost.item).load_only(Item.name, Item.emoji),
                noload(BuildingUpdateCost.building)
            ),
            selectinload(Building.creation_workers).options(
                load_only(BuildingCreationWorker.worker_id, BuildingCreationWorker.amount),
                joinedload(BuildingCreationWorker.worker).load_only(Worker.name, Worker.emoji),
                noload(BuildingCreationWorker.building)
            ),
            selectinload(Building.update_workers).options(
                load_only(BuildingUpdateWorker.worker_id, BuildingUpdateWorker.amount),
                joinedload(BuildingUpdateWorker.worker).load_only(Worker.name, Worker.emoji),
                noload(BuildingUpdateWorker.building)
            ),
            noload(Building.efficiencies),
            noload(Building.efficiencies_workers),
            noload(Building.castles_with_this_building)
        )
        .filter(Building.name == building_or_camp_name).limit(1)
    )
    building = q.scalar_one_or_none()
    if building:
        building_id = building.id
        q = await session.execute(select(CastleBuildings).filter(CastleBuildings.castle_id == castle_id,
                                                                 CastleBuildings.building_id == building_id).options(
            noload(CastleBuildings.castle),
            noload(CastleBuildings.building)
        ).limit(1))
        castle_building = q.scalar_one_or_none()
        level_building = castle_building.level_building
        if level_building == 0:
            costs: List[BuildingCreationCost] = building.creation_costs
            worker_costs: List[BuildingCreationWorker] = building.creation_workers
        else:
            costs: List[BuildingUpdateCost] = building.update_costs
            worker_costs: List[BuildingUpdateWorker] = building.update_workers
        list_costs = [f'{cost.item.emoji}{cost.item.name}: {cost.amount}' for cost in costs]
        workers_list = [f'{worker_cost.worker.emoji}{worker_cost.worker.name}: {worker_cost.amount}' for worker_cost in
                        worker_costs]
        list_costs.extend(workers_list)
        await state.update_data(list_costs=list_costs)
        form_cost = '\n'.join(list_costs)
        form = f""" {building.verbose_name} لول فعلی ساختمان: {level_building} 🏛
هزینه ارتقا یه لول بعدی💰:\n {form_cost}"""
        buttons = [[types.InlineKeyboardButton(text='✅', callback_data='accept_building_up')],
                   [types.InlineKeyboardButton(text='❌', callback_data='reject_building_up')]]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback.message.answer('🛠 ایا این ارتقا را تایید میکنید؟')
        await callback.message.edit_text(form, reply_markup=reply_markup)
        await state.update_data(building_name=building.name)
        await state.set_state(PlayerPanelStates.send_amount_level_to_up)
    else:
        q = await session.execute(
            select(Camp)
            .options(
                load_only(Camp.id, Camp.name, Camp.verbose_name, Camp.emoji),
                selectinload(Camp.creation_costs).options(
                    load_only(CampCreationCost.item_id, CampCreationCost.amount),
                    joinedload(CampCreationCost.item).load_only(Item.name, Item.emoji)
                ),
                selectinload(Camp.update_costs).options(
                    load_only(CampUpdateCost.item_id, CampUpdateCost.amount),
                    selectinload(CampUpdateCost.item).load_only(Item.name, Item.emoji)
                ),
                noload(Camp.camp_limitation),
                noload(Camp.castles_with_this_camp),
                noload(Camp.consumes_per_soldier_creation),
                noload(Camp.soldier)
            )
            .filter(Camp.name == building_or_camp_name).limit(1)
        )
        camp = q.scalar_one_or_none()
        q_camp = await session.execute(
            select(CastleCamps).filter(CastleCamps.camp_id == camp.id, CastleCamps.castle_id == castle_id).limit(
                1).options(noload(CastleCamps.camp), noload(CastleCamps.castle)))
        castle_camp = q_camp.scalar_one_or_none()
        level_camp = castle_camp.level_camp
        if level_camp == 0:
            camp_costs: List[CampCreationCost] = camp.creation_costs
        else:
            camp_costs: List[CampUpdateCost] = camp.update_costs
        list_costs = [f'{camp_cost.item.emoji}{camp_cost.item.name}: {camp_cost.amount}' for camp_cost in camp_costs]
        await state.update_data(list_costs=list_costs)
        form_cost = '\n'.join(list_costs)
        form = f"""🏕 {camp.verbose_name} لول فعلی کمپ  : {level_camp}
💰 هزینه ارتقا به لول بعدی
 {form_cost}"""
        buttons = [[types.InlineKeyboardButton(text='✅', callback_data=f'accept_camp_up')],
                   [types.InlineKeyboardButton(text='❌', callback_data='reject_building_up')]]
        reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await callback.message.answer('🛠 ایا این ارتقا را تایید میکنید؟')
        await callback.message.edit_text(form, reply_markup=reply_markup)
        await state.update_data(camp_name=camp.name)
        await state.set_state(PlayerPanelStates.send_amount_level_to_up)


@router.callback_query(PlayerPanelStates.send_amount_level_to_up)
async def perform_up_building(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    castle_id = data['castle_id']
    castle_level = data['castle_level']
    if callback.data == 'accept_building_up':
        building_name = data['building_name']
        list_costs = data['list_costs']
        building_stmt = (
            select(Building)
            .options(
                load_only(Building.id, Building.name),
                joinedload(Building.building_limit).load_only(
                    CastleLimitationBuilding.building_limitation
                ),
                noload(Building.creation_costs),
                noload(Building.update_costs),
                noload(Building.creation_workers),
                noload(Building.update_workers),
                noload(Building.efficiencies),
                noload(Building.efficiencies_workers),
                noload(Building.castles_with_this_building)
            )
            .filter(Building.name == data['building_name'])
            .limit(1)
        )
        building = (await session.execute(building_stmt)).unique().scalar_one()
        castle_building_stmt = (
            select(CastleBuildings)
            .options(load_only(CastleBuildings.level_building),
                     noload(CastleBuildings.castle),
                     noload(CastleBuildings.building))
            .where(
                CastleBuildings.castle_id == castle_id,
                CastleBuildings.building_id == building.id
            )
            .limit(1)
        )
        castle_building = (await session.execute(castle_building_stmt)).scalar_one()
        up_dict = {}
        for list_cost in list_costs:
            item_name, cost = list_cost.split(':')
            item_name = item_name[1:].strip()
            up_dict[item_name] = cost
        building_limit: CastleLimitationBuilding = building.building_limit
        limitation = json.loads(building_limit.building_limitation)
        limit_calculated = limitation[str(castle_level)]
        if castle_building.level_building + 1 > limit_calculated:
            await callback.message.edit_text('شما به سقف لول این ساختمان در لول قلعه خود رسیدید.')
            await state.clear()
            return
        can_procced = await check_building_up_supplies(castle_id=castle_id, dict_cost=up_dict, session=session)
        if can_procced:
            castle_building.level_building += 1
            await session.commit()
            await callback.message.answer('up performed')
            await callback.message.delete()
            await state.clear()
        else:
            await callback.message.edit_text('شما منابع کافی ندارید.')
            await state.clear()
            await session.rollback()
            return
    elif 'accept_camp_up':
        list_costs = data['list_costs']
        camp_stmt = (
            select(Camp)
            .options(
                load_only(Camp.id, Camp.name),
                selectinload(Camp.camp_limitation).load_only(
                    CastleLimitationCamp.camp_limitation
                ),
                selectinload(Camp.creation_costs).joinedload(CampCreationCost.item),
                selectinload(Camp.update_costs).joinedload(CampUpdateCost.item),
                noload(Camp.consumes_per_soldier_creation),
                noload(Camp.castles_with_this_camp)
            )
            .filter(Camp.name == data['camp_name'])
            .limit(1)
        )
        camp = (await session.execute(camp_stmt)).scalar_one()
        castle_camp_stmt = (
            select(CastleCamps)
            .options(load_only(CastleCamps.level_camp),
                     noload(CastleCamps.castle),
                     noload(CastleCamps.camp))
            .where(
                CastleCamps.castle_id == castle_id,
                CastleCamps.camp_id == camp.id
            )
            .limit(1)
        )
        castle_camp = (await session.execute(castle_camp_stmt)).scalar_one()
        up_dict = {}
        for list_cost in list_costs:
            item_name, cost = list_cost.split(':')
            item_name = item_name[1:].strip()
            up_dict[item_name] = cost
        camp_limit: CastleLimitationCamp = camp.camp_limitation
        limitation = json.loads(camp_limit.camp_limitation)
        limit_calculated = limitation[str(castle_level)]
        if castle_camp.level_camp + 1 > limit_calculated:
            await callback.message.edit_text('شما به سقف لول این ساختمان در لول قلعه خود رسیدید.')
            await state.clear()
            return
        can_procced = await can_procced_camp_up_supplies(castle_id=castle_id, dict_cost=up_dict, session=session)
        if can_procced:
            castle_camp.level_camp += 1
            await session.commit()
            await callback.message.answer('up performed')
            await callback.message.delete()
            await state.clear()

        else:
            await callback.message.edit_text('شما منابع کافی ندارید.')
            await state.clear()
            await session.rollback()
            return


@router.callback_query(PlayerPanelStates.choose_realm_trade)
async def check_realm_trade(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'cancel_trade_1':
        await callback.message.delete()
        await state.set_state(PlayerPanelStates.enter_economy_panel)
        return
    realm_name = callback.data
    q = await session.execute(
        select(Realm)
        .options(
            load_only(Realm.name, Realm.emoji),
            selectinload(Realm.castles).options(
                load_only(Castle.id, Castle.castle_name), noload(Castle.castle_soldiers),noload(Castle.castle_items),
                    noload(Castle.castle_wartools), noload(Castle.castle_workshop), noload(Castle.castle_workers),
                    noload(Castle.castle_camps), noload(Castle.castle_buildings), noload(Castle.castle_boats)), noload(Realm.realm_media)).filter(Realm.name == realm_name))
    realm = q.scalar_one_or_none()
    castles = realm.castles
    buttons = [
        [types.InlineKeyboardButton(text=realm_castle.castle_name, callback_data=realm_castle.castle_name)] for
        realm_castle in castles
    ]
    await state.update_data(realm_name=realm.name)
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='cancel_trade_2')])
    await callback.message.edit_reply_markup(reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
    await state.set_state(PlayerPanelStates.choose_castle_trade)


@router.callback_query(PlayerPanelStates.choose_castle_trade)
async def check_castle_trade(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'cancel_trade_2':
        q = await session.execute(
            select(Realm).options(load_only(Realm.name, Realm.emoji), noload(Realm.castles), noload(Realm.realm_media),selectinload(Realm.castles).options(
                load_only(Castle.id, Castle.castle_name),
                selectinload(Castle.castle_items).options(
                    load_only(CastleItems.item_id, CastleItems.value_amount),
                    joinedload(CastleItems.item).load_only(Item.name, Item.emoji)),noload(Castle.castle_soldiers),
                    noload(Castle.castle_wartools), noload(Castle.castle_workshop), noload(Castle.castle_workers),
                    noload(Castle.castle_camps), noload(Castle.castle_buildings), noload(Castle.castle_boats))))
        realms = q.scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=f'|{realm.emoji}|- {realm.name}', callback_data=f'{realm.name}')] for realm
            in realms
        ]
        buttons.append(
            [types.InlineKeyboardButton(text='🔙', callback_data='cancel_trade_1')]
        )
        await callback.message.edit_reply_markup(reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
        await state.set_state(PlayerPanelStates.choose_realm_trade)
        return
    castle_name = callback.data
    q = await session.execute(
        select(Castle)
        .options(
            load_only(Castle.id, Castle.chat_id),
            selectinload(Castle.castle_items).options(
                load_only(CastleItems.item_id, CastleItems.value_amount),
                joinedload(CastleItems.item).load_only(Item.id, Item.name, Item.emoji, Item.is_exchangable),
            ), noload(Castle.castle_camps),
            noload(Castle.castle_buildings),
            noload(Castle.castle_soldiers),
            noload(Castle.lord),
        )
        .filter(Castle.castle_name == castle_name)
    )
    castle = q.unique().scalar_one_or_none()
    if castle:
        await state.update_data(castle_id_trading_castle=castle.id, chat_id_trading_castle=castle.chat_id)
        castle_items = castle.castle_items
        buttons = [
            [types.InlineKeyboardButton(text=f'{castle_item.item.emoji} {castle_item.item.name}',
                                        callback_data=f'{castle_item.item.id}')] for castle_item in castle_items if
            castle_item.item.is_exchangable
        ]
        buttons.append(
            [types.InlineKeyboardButton(text='🔙', callback_data='cancel_trade_3')]
        )
        await callback.message.edit_text(text='🔨 قصد ارسال چه ایتمی را دارید؟',
                                         reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
        await state.set_state(PlayerPanelStates.choose_item_to_send)


@router.callback_query(PlayerPanelStates.choose_item_to_send)
async def check_item_to_send(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    if callback.data == 'cancel_trade_3':
        realm_name = data['realm_name']
        q = await session.execute(
            select(Realm).filter(Realm.name == realm_name).options(load_only(Realm.name, Realm.emoji),
                                                                   noload(Realm.realm_media)))
        realm = q.scalar_one_or_none()
        castles = realm.castles
        buttons = [
            [types.InlineKeyboardButton(text=realm_castle.castle_name, callback_data=realm_castle.castle_name)] for
            realm_castle in castles
        ]
        buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='cancel_trade_2')])
        await callback.message.answer('⚖️ با کدام قلعه قصد تجارت دارید؟',
                                      reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
        await callback.message.delete()
        await state.set_state(PlayerPanelStates.choose_castle_trade)
        return
    sending_item_id = callback.data
    await state.update_data(sending_item_id=sending_item_id)
    await callback.message.edit_text('?قصد ارسال چه مقدار ازین ایتم را دارید 🔨')
    await state.set_state(PlayerPanelStates.choose_amount_to_send)


@router.message(PlayerPanelStates.choose_amount_to_send)
async def check_amount_to_send(message: types.Message, state: FSMContext, session: AsyncSession):
    try:
        amount = int(message.text)
        if amount < 1:
            raise ValueError('must be positive')
        await state.update_data(sending_amount=amount)
        data = await state.get_data()
        castle_id = data['castle_id']
        q = await session.execute(select(Castle).filter(Castle.id == castle_id).options(noload(Castle.castle_soldiers),
                                                                                        noload(
                                                                                            Castle.castle_workers),
                                                                                        noload(Castle.castle_buildings),
                                                                                        noload(Castle.castle_camps), ))
        castle = q.unique().scalar_one_or_none()
        castle_items = castle.castle_items
        buttons = [
            [types.InlineKeyboardButton(text=f'{castle_item.item.emoji} {castle_item.item.name}',
                                        callback_data=f'{castle_item.item.id}')] for castle_item in castle_items if
            castle_item.item.is_exchangable
        ]
        buttons.append(
            [types.InlineKeyboardButton(text='🔙', callback_data='cancel_trade_4')]
        )
        await message.answer('🔨 ایتمی که قصد دریافت ان را دارید را انتخاب کنید',
                             reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
        await state.set_state(PlayerPanelStates.choose_item_to_receive)
    except ValueError:
        await message.answer('یک عدد کامل و مثبت وارد کنید.')
        await player_panel(message=message, state=state, session=session)


@router.callback_query(PlayerPanelStates.choose_item_to_receive)
async def check_item_to_receive(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'cancel_trade_4':
        await callback.message.edit_text('مبادله لغو شد.')
        await state.clear()
        return
    receive_item_id = callback.data
    await state.update_data(receive_item_id=receive_item_id)
    await callback.message.edit_text('🔨 قصد دریافت چه مقدار ازین ایتم را دارید؟')
    await state.set_state(PlayerPanelStates.choose_amount_to_receive)


@router.message(PlayerPanelStates.choose_amount_to_receive)
async def check_amount_to_receive_and_send_request(message: types.Message, state: FSMContext, session: AsyncSession):
    try:
        amount = int(message.text)
        if amount < 1:
            raise ValueError('must be positive')
        data = await state.get_data()
        chat_id_trading_castle = data['chat_id_trading_castle']
        castle_id = data['castle_id']
        sending_item_id = data['sending_item_id']
        sending_amount = data['sending_amount']
        receive_item_id = data['receive_item_id']
        q = await session.execute(select(Item).filter(Item.id == receive_item_id).options())
        recieve_item = q.scalar_one_or_none()
        receive_amount = amount
        q = await session.execute(
            select(CastleItems).filter(CastleItems.item_id == sending_item_id, CastleItems.castle_id == castle_id))
        sending_castle_item = q.scalar_one()
        if sending_castle_item.value_amount < sending_amount:
            await message.answer('❌ از ایتمی که قصد ارسال ان را دارید به اندازه کافی موجود نیست')
            await state.set_state(PlayerPanelStates.choose_main_field)
            return
        msg_trade = f"""
        ایتم درخواست شده: {recieve_item.name}
        مقدار درخواست: {receive_amount}
        ایتم ارسال شده: {sending_castle_item.item.name}
        مقدار ارسال: {sending_amount}"""
        buttons = [
            [types.InlineKeyboardButton(text='✅',
                                        callback_data=f'accept_trade:{castle_id}:{sending_item_id}:{sending_amount}:{receive_item_id}:{receive_amount}')],
            [types.InlineKeyboardButton(text='❌', callback_data=f'cancel_trade:{castle_id}')]
        ]

        await bot.send_message(chat_id=chat_id_trading_castle,
                               text=f""" درخواست تجارت توسط قلعه {sending_castle_item.castle.castle_name}
ایتم درخواست شده: {recieve_item.name}
مقدار درخواست: {receive_amount}
ایتم ارسال شده: {sending_castle_item.item.name}
مقدار ارسال: {sending_amount}""", reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))
        await message.answer('درخواست مبادله به قلعه مدنظر ارسال شد')
        await player_panel(message=message, state=state, session=session)
    except ValueError:
        await message.answer('یک عدد کامل و مثبت باید وارد کنید')
        await player_panel(message=message, state=state, session=session)


@router.callback_query(lambda callback: callback.data.startswith('accept_trade'))
async def accept_trade(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = callback.data.split(':')
    sender_castle_id = data[1]
    sender_castle = await session.execute(select(Castle).filter(Castle.id == sender_castle_id))
    sender_castle = sender_castle.unique().scalar_one_or_none()
    sending_item_id = data[2]
    sending_amount = int(data[3])
    receive_item_id = data[4]
    receive_amount = int(data[5])
    receiver_chat_id = callback.message.chat.id
    q = await session.execute(select(Castle).filter(Castle.chat_id == receiver_chat_id))
    receiving_castle = q.unique().scalar_one_or_none()
    q = await session.execute(select(CastleItems).filter(CastleItems.item_id == receive_item_id,
                                                         CastleItems.castle_id == receiving_castle.id))
    receive_item = q.scalar_one_or_none()

    if receive_item.value_amount < int(receive_amount):
        await callback.message.edit_text('شما مقدار کافی  واسه این مبادله را ندارید ❌')
        await bot.send_message(chat_id=sender_castle.chat_id, text='مبادله قبول نشد ❌')
        return
    receive_item.value_amount -= receive_amount
    q = await session.execute(select(CastleItems).filter(CastleItems.item_id == sending_item_id,
                                                         CastleItems.castle_id == receiving_castle.id))
    castle_decrease_send_item = q.scalar_one_or_none()
    castle_decrease_send_item.value_amount += sending_amount
    q = await session.execute(
        select(CastleItems).filter(CastleItems.item_id == sending_item_id, CastleItems.castle_id == sender_castle_id))
    sender_castle_item = q.scalar_one_or_none()
    sender_castle_item.value_amount -= sending_amount
    q = await session.execute(
        select(CastleItems).filter(CastleItems.item_id == receive_item_id, CastleItems.castle_id == sender_castle_id))
    sender_recieve_item = q.scalar_one_or_none()
    sender_recieve_item.value_amount += receive_amount
    msg_trade = f"""
           ایتم درخواست شده: {sender_recieve_item.item.name}
           مقدار درخواست: {receive_amount}
           ایتم ارسال شده: {receive_item.item.name}
           مقدار ارسال: {sending_amount}"""
    await session.commit()
    await callback.message.edit_text(f'''تجارت با موفقیت انجام شد. ✅
   {msg_trade} ''')
    await bot.send_message(chat_id=sender_castle.chat_id, text=f'مبادله انجام شد ✅ \n {msg_trade} ')
    return

@router.message(lambda message: message.text == 'دارایی')
async def see_asset_w(message:types.Message, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(Castle.id).filter(Castle.chat_id == message.chat.id))
    castle_id = q.scalar_one_or_none()
    await show_asset(castle_id, message=message,state=state, session=session)