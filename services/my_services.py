import datetime
import logging
from collections import defaultdict
from typing import Callable, Optional, List, Any, DefaultDict

from aiogram import types
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy import select, ColumnElement
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only, joinedload, selectinload, noload

from app.bot_db.models import User, Building, Camp, Item, Worker, Castle, CastleBuildings, BuildingEfficiencies, \
    BuildingEfficiencyWorkers, CastleItems, CastleWorkers, CastleCamps, CampConsumes, CastleSoldiers, Realm, Lord, \
    Soldier
from bot_instance import session


async def get_user(session: AsyncSession, user_telegram_id: int):
    q = await session.execute(select(User).filter(User.telegram_id == user_telegram_id))
    user = q.scalar_one_or_none()
    return user


async def perform_building_cancellation(session: AsyncSession, message: types.Message, state: FSMContext,
                                        building_id: int, func, text: str = None):
    if text is not None:
        await message.reply(text)
    q_building = await session.execute(select(Building).filter(Building.id == building_id))
    building = q_building.scalar_one_or_none()
    await session.delete(building)
    await session.commit()
    await func(message, state)
    return


async def perform_camp_cancellation(session: AsyncSession, message: types.Message, state: FSMContext, camp_id: int,
                                    func, text: str = None):
    if text is not None:
        await message.reply(text)
    q_camp = await session.execute(select(Camp).filter(Camp.id == camp_id))
    camp = q_camp.scalar_one_or_none()
    await session.delete(camp)
    await session.commit()
    await func(message, state)
    return


async def relation_with_item_creation(l_form, session, message: types.Message, state: FSMContext, camp_id, func):
    camp_update_item_dict = {}
    for item in l_form:
        item = item.strip()
        name_item, create_price = item.split(':')
        name_item = name_item[1:].strip()
        try:
            create_price = int(create_price.strip())
            if create_price < 0:
                raise ValueError('از عددی مثبت استفاده کنید')
            elif create_price == 0:
                continue
            q = await session.execute(select(Item.id).filter(Item.name == name_item))
            itm_id = q.scalar_one()
            if itm_id:
                camp_update_item_dict[itm_id] = create_price
            else:
                text = '❌ یکی از ایتم های استفاده شده در لیست ایتم ها وجود ندارد'
                await perform_camp_cancellation(session, message, state, camp_id, func, text)
                return 'False'
        except ValueError:
            text = '❌ مقدار لازم برای هر ایتم باید عددی مثبت و کامل باشد'
            await perform_camp_cancellation(session=session, message=message, state=state, text=text,
                                            camp_id=camp_id, func=func)
            return 'False'
        except NoResultFound as e:
            text = '❌ یکی از ایتم های استفاده شده در لیست ایتم ها وجود ندارد'
            logging.error(e)
            await perform_camp_cancellation(session, message, state, camp_id, func, text)
            return 'False'
    return camp_update_item_dict


async def relation_with_item_and_worker_creation(l_form, session, message: types.Message, state: FSMContext,
                                                 building_id, func):
    building_create_item_dict = {}
    building_create_worker_dict = {}
    for item in l_form:
        name_item, create_price = item.split(':')
        name_item = name_item[1:].strip()
        try:
            create_price = int(create_price)
            if create_price < 0:
                raise ValueError('از عددی مثبت استفاده کنید')
            elif create_price == 0:
                continue
            q = await session.execute(select(Item.id).filter(Item.name == name_item))
            itm_id = q.scalar_one_or_none()
            if itm_id:
                building_create_item_dict[itm_id] = create_price
            else:
                q = await session.execute(select(Worker.id).filter(Worker.name == name_item))
                worker_id = q.scalar_one_or_none()
                if worker_id:
                    building_create_worker_dict[worker_id] = create_price
                else:
                    text = '❌ یکی از ایتم های استفاده شده در لیست ایتم ها وجود ندارد'
                    await perform_building_cancellation(session=session, message=message, state=state, text=text,
                                                        building_id=building_id, func=func)
                    return 'False', 'False'
        except ValueError:
            text = '❌ مقدار لازم برای هر ایتم باید عددی مثبت و کامل باشد'
            await perform_building_cancellation(session=session, message=message, state=state, text=text,
                                                building_id=building_id, func=func)
            return 'False', 'False'
    return building_create_item_dict, building_create_worker_dict


async def castle_upgrade_relation_with_items(l_form, session, message: types.Message, state: FSMContext, func):
    castle_upgrade_item_dict = {}
    castle_upgrade_worker_dict = {}
    for item in l_form:
        name_item, create_price = item.split(':')
        name_item = name_item[1:].strip()
        try:
            create_price = int(create_price)
            if create_price < 0:
                raise ValueError('از عددی مثبت استفاده کنید')
            elif create_price == 0:
                continue
            q = await session.execute(select(Item.id).filter(Item.name == name_item))
            itm_id = q.scalar_one_or_none()
            if itm_id:
                castle_upgrade_item_dict[itm_id] = create_price
            else:
                q = await session.execute(select(Worker.id).filter(Worker.name == name_item))
                worker_id = q.scalar_one_or_none()
                if worker_id:
                    castle_upgrade_worker_dict[worker_id] = create_price
                else:
                    await func(message=message, state=state)
                    return 'False', 'False'
        except ValueError:
            await func(message=message, state=state)
            return 'False', 'False'
    return castle_upgrade_item_dict, castle_upgrade_worker_dict


async def weekly_upgrade_castle(castle_id, session: AsyncSession, message: types.Message, state: FSMContext, form: str,
                                func: Callable):
    try:
        q = await session.execute(select(Castle).filter(Castle.id == castle_id))
        castle = q.unique().scalar_one()
        l_form = form.split('\n')
        accepted_building_updates: Optional[List[Building]] = []
        accepted_camp_updates: Optional[List[Camp]] = []
        for building in l_form:
            name, is_accepted = building.split(':')
            is_accepted = True if is_accepted == '✅' else False
            if is_accepted:
                q = await session.execute(select(Building).filter(Building.name == name))
                building = q.scalar_one_or_none()
                if building:

                    accepted_building_updates.append(building)
                else:
                    q = await session.execute(select(Camp).filter(Camp.name == name))
                    camp = q.scalar_one_or_none()
                    if camp:
                        accepted_camp_updates.append(camp)
                    else:
                        await message.answer('یکی از کمپ یا ساختمان ها مشکل داشت.')
                        await func(message=message, state=state)
                        return
        for building in accepted_building_updates:
            q = await session.execute(select(CastleBuildings).filter(CastleBuildings.building_id == building.id,
                                                                     CastleBuildings.castle_id == castle_id))
            castle_building = q.scalar_one()
            building_item_efficiencies: List[BuildingEfficiencies] = castle_building.building.efficiencies
            building_worker_efficiencies: List[
                BuildingEfficiencyWorkers] = castle_building.building.efficiencies_workers
            for efficiency in building_item_efficiencies:
                item_id, amount_up_per_level = efficiency.item_id, efficiency.amount
                query = await session.execute(
                    select(CastleItems).filter(CastleItems.item_id == item_id, CastleItems.castle_id == castle_id))
                castle_item = query.scalar_one_or_none()
                castle_item.value_amount += amount_up_per_level * castle_building.level_building
            for worker_efficiency in building_worker_efficiencies:
                worker_id, amount_up_per_level = worker_efficiency.worker_id, worker_efficiency.amount
                query = await session.execute(select(CastleWorkers).filter(CastleWorkers.worker_id == worker_id,
                                                                           CastleWorkers.castle_id == castle_id))
                castle_worker = query.scalar_one_or_none()
                castle_worker.value_amount += amount_up_per_level * castle_building.level_building
        castle_workers: List[CastleWorkers] = castle.castle_workers
        await session.commit()
        await message.answer('buildings done')
        for castle_worker in castle_workers:
            worker = castle_worker.worker
            amount_worker = castle_worker.value_amount
            worker_consumes = worker.consumed_items
            worker_item_consume_per_worker = {}
            castle_items_for_consume = {}

            async def check_castle_worker_consume():
                for item_id, amount in worker_item_consume_per_worker.items():
                    if castle_items_for_consume[item_id] < amount:
                        return False
                return True

            for worker_consume in worker_consumes:
                worker_item_consume_per_worker[worker_consume.item_id] = worker_consume.amount
                q = await session.execute(select(CastleItems).filter(CastleItems.item_id == worker_consume.item_id,
                                                                     CastleItems.castle_id == castle_id))
                castle_item = q.scalar_one()
                castle_items_for_consume[castle_item.item_id] = castle_item.value_amount
            dying_workers_consumes = defaultdict(int)
            not_repeating_workers = castle_worker.not_avaiable_worker_amount
            if castle_worker.not_avaiable_worker_amount > 0:
                max_hungry_workers = castle_worker.not_avaiable_worker_amount
                hungry_workers_to_remove = 0
                while await check_castle_worker_consume() and max_hungry_workers > 0:
                    for item_id, amount in worker_item_consume_per_worker.items():
                        dying_workers_consumes[item_id] += amount
                        castle_items_for_consume[item_id] -= amount
                        max_hungry_workers -= 1
                        hungry_workers_to_remove += 1
                castle_worker.not_avaiable_worker_amount -= hungry_workers_to_remove
                for dying_worker_item_id, amount in dying_workers_consumes.items():
                    q = await session.execute(select(CastleItems).filter(CastleItems.item_id == dying_worker_item_id,
                                                                         CastleItems.castle_id == castle_id))
                    castle_item = q.scalar_one()
                    castle_item.value_amount -= amount
            await message.answer(f'{castle_worker.not_avaiable_worker_amount} stayed hungry')
            if castle_worker.not_avaiable_worker_amount > 0:
                castle_worker.value_amount -= castle_worker.not_avaiable_worker_amount
                logging.info(
                    msg=f'{castle.castle_name} amount {castle_worker.not_avaiable_worker_amount} died of hunger')
                castle_worker.not_avaiable_worker_amount = 0
            await session.commit()
            await message.answer('suspended workers done')
            all_workers = amount_worker - not_repeating_workers
            satisfied_workers = 0
            final_worker_consumes = defaultdict(int)
            while await check_castle_worker_consume() and all_workers > 0:
                all_workers -= 1
                satisfied_workers += 1
                for item_id, amount in worker_item_consume_per_worker.items():
                    final_worker_consumes[item_id] += amount
                    castle_items_for_consume[item_id] -= amount
            print('final consumes for workers', final_worker_consumes)
            for final_consume_item_id, value in final_worker_consumes.items():
                q = await session.execute(select(CastleItems).filter(CastleItems.item_id == final_consume_item_id,
                                                                     CastleItems.castle_id == castle_id))
                castle_item = q.scalar_one()
                castle_item.value_amount -= value
            if all_workers > 0:
                logging.info(f'{amount_worker} amount didn"t get enough food and will suspend this week')
                castle_worker.not_avaiable_worker_amount += all_workers
        await message.answer('all workers done')
        await session.commit()
        castle_soldiers: List[CastleSoldiers] = castle.castle_soldiers
        for castle_soldier in castle_soldiers:
            soldier = castle_soldier.soldier
            amount_soldier = castle_soldier.value_amount
            soldier_consumes = soldier.soldier_consumes
            soldier_item_consume_per_soldier = {}
            castle_items_for_soldier_consume = {}

            async def check_castle_soldier_consume():
                for item_id, amount in soldier_item_consume_per_soldier.items():
                    if castle_items_for_soldier_consume[item_id] < amount:
                        return False
                return True

            for soldier_consume in soldier_consumes:
                soldier_item_consume_per_soldier[soldier_consume.item_id] = soldier_consume.amount
                q = await session.execute(
                    select(CastleItems).filter(CastleItems.item_id == soldier_consume.item_id,
                                               CastleItems.castle_id == castle_id))
                castle_item = q.scalar_one()
                castle_items_for_soldier_consume[castle_item.item_id] = castle_item.value_amount
            dying_soldier_consumes = defaultdict(int)
            not_repeating_soldiers = castle_soldier.not_avaiable_soldier_amount
            if castle_soldier.not_avaiable_soldier_amount > 0:
                max_hungry_soldiers = castle_soldier.not_avaiable_soldier_amount
                hungry_soldiers_to_remove = 0
                while await check_castle_soldier_consume() and max_hungry_soldiers > 0:
                    for item_id, amount in soldier_item_consume_per_soldier.items():
                        dying_soldier_consumes[item_id] += amount
                        castle_items_for_soldier_consume[item_id] -= amount
                        max_hungry_soldiers -= 1
                        hungry_soldiers_to_remove += 1
                castle_soldier.not_avaiable_soldier_amount -= hungry_soldiers_to_remove
                for dying_soldier_item_id, amount in dying_soldier_consumes.items():
                    q = await session.execute(select(CastleItems).filter(CastleItems.item_id == dying_soldier_item_id,
                                                                         CastleItems.castle_id == castle_id, ))
                    castle_item = q.scalar_one()
                    castle_item.value_amount -= amount
                await message.answer(f'{castle_soldier.not_avaiable_soldier_amount} stayed hungry and died soldier')
                if castle_soldier.not_avaiable_soldier_amount > 0:
                    castle_soldier.value_amount -= castle_soldier.not_avaiable_soldier_amount
                    logging.info(
                        msg=f'{castle.castle_name} amount {castle_soldier.not_avaiable_soldier_amount} died of hunger')
                    castle_soldier.not_avaiable_soldier_amount = 0
                await session.commit()
                await message.answer('suspended soldiers done')
            all_soldiers = amount_soldier - not_repeating_soldiers
            satisfied_soldiers = 0
            final_soldier_consumes = defaultdict(int)
            while await  check_castle_soldier_consume() and all_soldiers > 0:
                all_soldiers -= 1
                satisfied_soldiers += 1
                for item_id, amount in soldier_item_consume_per_soldier.items():
                    final_soldier_consumes[item_id] += amount
                    castle_items_for_soldier_consume[item_id] -= amount
            for final_consume_soldier_item_id, amount in final_soldier_consumes.items():
                q = await session.execute(
                    select(CastleItems).filter(CastleItems.item_id == final_consume_soldier_item_id,
                                               CastleItems.castle_id == castle_id))
                castle_item = q.scalar_one()
                castle_item.value_amount -= amount
            if all_soldiers > 0:
                castle_soldier.not_avaiable_soldier_amount += all_soldiers
            await session.commit()
            await message.answer('all soldiers done')
        for camp in accepted_camp_updates:
            q = await session.execute(
                select(CastleCamps).filter(CastleCamps.camp_id == camp.id, CastleCamps.castle_id == castle_id))
            castle_camp = q.scalar_one_or_none()
            camp_level = castle_camp.level_camp
            camp_soldier_id, efficiency_amount, camp_consumes = camp.efficiency_soldier_id, camp.efficiency_amount, camp.consumes_per_soldier_creation
            camp_consumes: Optional[List[CampConsumes]] = camp_consumes
            dict_camp_consumes = {}
            dict_castle_asset_items_consumes = {}
            for camp_consume in camp_consumes:
                dict_camp_consumes[camp_consume.item_id] = camp_consume.amount
                for castle_item in castle.castle_items:
                    if castle_item.item_id == camp_consume.item_id:
                        dict_castle_asset_items_consumes[camp_consume.item_id] = castle_item.value_amount

            async def check_soldier_consume():
                for item_id_consume, amount_consume in dict_camp_consumes.items():
                    if dict_castle_asset_items_consumes[item_id_consume] < amount_consume:
                        return False
                return True

            q = await session.execute(select(CastleSoldiers).filter(CastleSoldiers.castle_id == castle_id,
                                                                    CastleSoldiers.soldier_id == camp_soldier_id))
            castle_soldier = q.scalar_one()
            maximum_camp_eff = camp_level * efficiency_amount
            final_items_consumes = defaultdict(int)
            soldier_final_outcome = 0
            while await check_soldier_consume() and maximum_camp_eff > 0:
                maximum_camp_eff -= 1
                soldier_final_outcome += 1
                for item_id, amount in dict_camp_consumes.items():
                    dict_castle_asset_items_consumes[item_id] -= amount
                    final_items_consumes[item_id] += amount
            await message.answer(f'{camp.name} created {camp.soldier.name} amount {soldier_final_outcome}')
            for item_id, amount in final_items_consumes.items():
                q = await session.execute(
                    select(CastleItems).filter(CastleItems.item_id == item_id, CastleItems.castle_id == castle_id))
                castle_item = q.scalar_one()
                castle_item.value_amount -= amount
                await message.answer(f'item id {item_id} was consumed amount {amount} for this camp up')
            castle_soldier.value_amount += soldier_final_outcome
        await message.answer('up performed')
        await session.commit()
    except NoResultFound:
        await message.answer('قلعه مدنظر شما پیدا نشد')
        await func(message=message, state=state)
        return


async def prepare_castle_slaves(castle: Castle):
    castle_workers = castle.castle_workers
    l_form = []
    for castle_worker in castle_workers:
        l_form.append(
            f'|{castle_worker.worker.emoji}|~{castle_worker.worker.verbose_name} : {castle_worker.value_amount}')
    return '\n'.join(l_form)


async def prepare_castle_items(castle: Castle):
    castle_items = castle.castle_items
    l_form = []
    for castle_item in castle_items:
        l_form.append(f'|{castle_item.item.emoji}|~{castle_item.item.verbose_name} : {castle_item.value_amount}')
    return '\n'.join(l_form)


async def prepare_castle_buildings(castle: Castle):
    castle_buildings = castle.castle_buildings
    l_form = []
    for castle_building in castle_buildings:
        l_efficiency = []
        for efficiency in castle_building.building.efficiencies:
            l_efficiency.append(str(efficiency.amount * castle_building.level_building))
        for worker_eff in castle_building.building.efficiencies_workers:
            l_efficiency.append(str(worker_eff.amount * castle_building.level_building))
        efficiency = ','.join(l_efficiency)
        l_form.append(
            f'|{castle_building.building.emoji}|~{castle_building.building.verbose_name} [{castle_building.level_building}] : {efficiency}')
    return '\n'.join(l_form)


async def prepare_castle_soldiers(castle: Castle):
    castle_soldiers = castle.castle_soldiers
    l_form = []
    for castle_soldier in castle_soldiers:
        l_form.append(
            f'|{castle_soldier.soldier.emoji}|~{castle_soldier.soldier.verbose_name} : {castle_soldier.value_amount}')
    return '\n'.join(l_form)


async def prepare_castle_camps(castle: Castle):
    castle_camps = castle.castle_camps
    l_form = []
    for castle_camp in castle_camps:
        l_form.append(
            f'|{castle_camp.camp.emoji}|~{castle_camp.camp.verbose_name} [{castle_camp.level_camp}] : {castle_camp.camp.efficiency_amount * castle_camp.level_camp}')
    return '\n'.join(l_form)


async def show_asset(castle_id, message: Message, state: FSMContext, session: AsyncSession):
    castle = (await session.execute(
        select(Castle)
        .options(
            load_only(Castle.id, Castle.castle_name, Castle.popularity, Castle.spirit),
            joinedload(Castle.realm).load_only(Realm.name, Realm.emoji),
            joinedload(Castle.lord).load_only(Lord.name),
            selectinload(Castle.castle_wartools), selectinload(Castle.castle_workshop),
            selectinload(Castle.castle_port), selectinload(Castle.castle_boats),
            selectinload(Castle.castle_workers).options(
                load_only(CastleWorkers.value_amount),
                joinedload(CastleWorkers.worker).load_only(Worker.emoji, Worker.verbose_name)
            ),
            selectinload(Castle.castle_items).options(
                load_only(CastleItems.value_amount),
                joinedload(CastleItems.item).load_only(Item.emoji, Item.verbose_name)
            ),
            selectinload(Castle.castle_buildings).options(
                load_only(CastleBuildings.level_building),
                joinedload(CastleBuildings.building).options(
                    load_only(Building.emoji, Building.verbose_name),
                    joinedload(Building.efficiencies).load_only(BuildingEfficiencies.amount)
                )
            ),
            selectinload(Castle.castle_soldiers).options(
                load_only(CastleSoldiers.value_amount),
                joinedload(CastleSoldiers.soldier).load_only(Soldier.emoji, Soldier.verbose_name)
            ),
            selectinload(Castle.castle_camps).options(
                load_only(CastleCamps.level_camp),
                joinedload(CastleCamps.camp).options(
                    load_only(Camp.emoji, Camp.verbose_name, Camp.efficiency_amount)
                )
            )
        )
        .filter(Castle.id == castle_id)
    )).unique().scalar_one()
    form_workers = await prepare_castle_slaves(castle)
    form_items = await prepare_castle_items(castle)
    form_buildings = await prepare_castle_buildings(castle)
    form_soldiers = await prepare_castle_soldiers(castle)
    form_camps = await prepare_castle_camps(castle)
    time = datetime.datetime.now()
    formated_time = time.strftime('%Y-%m-%d %H:%M:%S')
    castle_workshop_level = castle.castle_workshop.level
    castle_wartools = castle.castle_wartools
    l_wartol = [f'{castle_wartool.wartool.emoji} {castle_wartool.wartool.name}: {castle_wartool.amount}' for  castle_wartool in castle_wartools]
    caslte_port_level = castle.castle_port.level
    boats = castle.castle_boats
    l_boats = [f'{boat.boat.emoji}: {boat.boat.name}: {boat.amount}' for boat in boats]
    asset_message = f"""[🚩] اقلیم : {castle.realm.emoji} {castle.realm.name} {castle.realm.emoji}
[🗺] قلعه [1] : {castle.castle_name}
[👑]- فرمانده : {castle.lord.name}
❤️ محبوبیتت : {castle.popularity}
✨ روحیه: {castle.spirit}

[👥]- مردم :
{form_workers}

[📜]- آیتم های دارایی :
{form_items}

[🏯]- ساختمان ها :
{form_buildings}
      
[⚔️]- ارتش:
{form_soldiers}
 
[🪜]- کارگاه ادوات[{castle_workshop_level}]:
{'\n'.join(l_wartol)}'


[⚓️]- اسکله[{caslte_port_level}]:
{'\n'.join(l_boats)}

[⛺️]- کمپ های نظامی :
{form_camps}

{time}
    """
    await message.answer(asset_message)


async def check_building_up_supplies(castle_id: int, dict_cost: dict, session: AsyncSession) -> bool:
    all_names = list(dict_cost.keys())
    item_result = await session.execute(
        select(Item.name, Item.id)
        .filter(Item.name.in_(all_names))
    )
    items = {name: id for name, id in item_result.all()}
    worker_result = await session.execute(
        select(Worker.name, Worker.id)
        .filter(Worker.name.in_(all_names))
    )
    workers = {name: id for name, id in worker_result.all()}
    item_ids = list(items.values())
    worker_ids = list(workers.values())
    castle_items = {}
    if item_ids:
        item_amounts = await session.execute(
            select(CastleItems.item_id, CastleItems.value_amount)
            .filter(
                CastleItems.castle_id == castle_id,
                CastleItems.item_id.in_(item_ids)))
        castle_items = dict(item_amounts.all())
    castle_workers = {}
    if worker_ids:
        worker_amounts = await session.execute(
            select(CastleWorkers.worker_id, CastleWorkers.value_amount)
            .filter(
                CastleWorkers.castle_id == castle_id,
                CastleWorkers.worker_id.in_(worker_ids)
            ).options(noload(CastleWorkers.worker), noload(CastleWorkers.castle))
        )
        castle_workers = dict(worker_amounts.all())
    for name, cost in dict_cost.items():
        if name in items:
            if castle_items.get(items[name], 0) < int(cost):
                return False
        elif name in workers:
            if castle_workers.get(workers[name], 0) < int(cost):
                return False
        else:
            # Handle case where name isn't found
            return False

    return True


async def can_procced_camp_up_supplies(castle_id: int, dict_cost: dict, session: AsyncSession) -> bool:
    item_ids = {name: id for (name, id) in await session.execute(
        select(Item.name, Item.id).filter(Item.name.in_(dict_cost.keys()))
    )} if dict_cost else {}
    castle_item_amounts = {item_id: amount for (item_id, amount) in await session.execute(
        select(CastleItems.item_id, CastleItems.value_amount)
        .filter(CastleItems.castle_id == castle_id)
    )} if item_ids else {}
    for name, cost in dict_cost.items():
        item_id = item_ids.get(name)
        if not item_id or castle_item_amounts.get(item_id, 0) < int(cost):
            return False
    return True


import time
import asyncio
from functools import wraps
from collections import defaultdict
from typing import Callable, Awaitable, Union
from aiogram import types

# Global storage for rate limiting
user_usage = defaultdict(lambda: defaultdict(list))
usage_lock = asyncio.Lock()


def rate_limit(max_requests: int, time_window: int):
    """Decorator to enforce rate limits on handlers"""

    def decorator(handler: Callable[[Union[types.Message, types.CallbackQuery]], Awaitable[None]]):
        @wraps(handler)
        async def wrapper(event: Union[types.Message, types.CallbackQuery], *args, **kwargs):
            user_id = event.from_user.id
            handler_key = handler.__name__  # Unique key per handler

            async with usage_lock:
                # Cleanup old entries and check limits
                current_time = time.time()
                timestamps = user_usage[user_id][handler_key]

                # Remove timestamps older than time window
                valid_timestamps = [ts for ts in timestamps if current_time - ts <= time_window]

                if len(valid_timestamps) >= max_requests:
                    # Rate limit exceeded
                    if isinstance(event, types.Message):
                        await event.answer(f"❌ Too many requests! Please wait {time_window // 60} minutes.")
                    elif isinstance(event, types.CallbackQuery):
                        await event.answer("❌ Too many requests!", show_alert=True)
                    return

                # Update timestamps
                valid_timestamps.append(current_time)
                user_usage[user_id][handler_key] = valid_timestamps

            # Proceed to handler
            return await handler(event, *args, **kwargs)

        return wrapper

    return decorator
