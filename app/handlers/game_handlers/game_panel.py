import logging
from typing import List
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession
from app.bot_db.models import CastleSoldiers, CastleBuildings, CastleCamps, Building, Camp
from app.bot_db.models import CastleWorkers
from bot_instance import bot
from .states import ControlRealmStates, AssetPanelStates, CastleUpStates, SendPhotoStates
from app.bot_db.db import async_session_maker
from app.filters import IsAdmin
from aiogram import Router, types
from aiogram.filters import Command
from app.bot_db.models import Realm, Item, Worker, WorkerConsumes, Soldier, SoldierConsumes, Castle, CastleItems
from services.my_services import weekly_upgrade_castle
router = Router()


@router.message(Command('game_panel'), IsAdmin(async_session_maker=async_session_maker))
async def gm_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='|🌴|- مدیریت اقلیم')],
        [types.KeyboardButton(text='|💸|- مدیریت دارایی')],
        [types.KeyboardButton(text='|📸|- مدیریت رسانه')],
        [types.KeyboardButton(text='|🏰|- مدیریت قلعه ها')],
        [types.KeyboardButton(text='|🤖|- مدیریت ربات')],
        [types.KeyboardButton(text='|⚡|- اپ')],
        [types.KeyboardButton(text='|⚙️|- اپ هفتگی')],
        [types.KeyboardButton(text='|🪖|- مدیریت کارگاه ادوات')],
        [types.KeyboardButton(text='|🛥️|- مدیریت بندر')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.reply('|👤|-به پنل ادمین خوش امدید', reply_markup=keyboard)


@router.message(lambda message: message.text == '|⚙️|- اپ هفتگی', IsAdmin(async_session_maker=async_session_maker))
async def weekly_up_panel(message: types.Message, state: FSMContext, session: AsyncSession):
    await state.clear()
    q = await session.execute(select(Castle))
    castles = q.unique().scalars().all()
    buttons = [
        [types.KeyboardButton(text=castle.castle_name)] for castle in castles
    ]
    buttons.append([types.KeyboardButton(text='تمامی قلعه ها')])
    buttons.append([types.KeyboardButton(text='🔙')])
    await message.answer('⛓️ قلعه مدنظر خود را برای اپ انتخاب کنید.',
                         reply_markup=types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True))
    await state.set_state(CastleUpStates.choose_castle_for_weekly_update)


@router.message(CastleUpStates.choose_castle_for_weekly_update)
async def choose_buildings_that_will_have_efficiency(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await gm_panel(message, state)
        return
    elif message.text == 'تمامی قلعه ها':
        q = await session.execute(select(Castle))
        castles = q.unique().scalars().all()
        for castle in castles:
            try:
                castle_buildings = castle.castle_buildings
                castle_camps = castle.castle_camps
                form_buildings = [f'{castle_building.building.name}:✅' for castle_building in castle_buildings]
                form_camps = [f'{castle_camp.camp.name}:✅' for castle_camp in castle_camps]
                form_camps.extend(form_buildings)
                form = '\n'.join(form_camps)
                await weekly_upgrade_castle(castle.id,session=session,message=message,state=state,form=form,func=gm_panel)
                await message.answer(f'up performed for {castle.castle_name}')
            except Exception as e:
                await message.answer(str(e))
        return
    castle_name = message.text
    q = await session.execute(select(Castle).filter(Castle.castle_name == castle_name))
    castle = q.unique().scalar_one()
    await state.update_data(castle_id= castle.id)
    castle_buildings = castle.castle_buildings
    castle_camps = castle.castle_camps
    form_buildings = [f'{castle_building.building.name}:✅' for castle_building in castle_buildings]
    form_camps = [f'{castle_camp.camp.name}:✅' for castle_camp in castle_camps]
    form_camps.extend(form_buildings)
    form = '\n'.join(form_camps)
    await message.answer(
        'میخواهید کدام ساختمان هارا اپدیت کنید؟ اگر قصد این را دارید که که اپدیت ساختمانی را غیرفعال کنید ❌ را جلوی ان ساختمان جایگزین کنید.')
    await message.answer(form)
    await state.set_state(CastleUpStates.perform_weekly_update)


@router.message(CastleUpStates.perform_weekly_update)
async def weekly_up_done(message: types.Message, state: FSMContext, session: AsyncSession):
    form = message.text
    data = await state.get_data()
    castle_id = data['castle_id']
    await weekly_upgrade_castle(castle_id=castle_id,session=session,message=message,state=state,form=form,func=gm_panel)


@router.message(lambda message: message.text == '|⚡|- اپ', IsAdmin(async_session_maker=async_session_maker))
async def up_panel(message: types.Message, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(Castle))
    castles = q.unique().scalars().all()
    buttons = [
        [types.KeyboardButton(text=castle.castle_name)] for castle in castles
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer('📌 کدام قلعه را میخواهید اپ کنید؟', reply_markup=reply_markup)
    await state.set_state(CastleUpStates.choose_castle)


@router.message(CastleUpStates.choose_castle)
async def ask_for_form_up(message: types.Message, state: FSMContext, session: AsyncSession):
    castle_name = message.text
    q = await session.execute(select(Castle).filter(Castle.castle_name == castle_name))
    castle = q.unique().scalar_one()
    await state.update_data(castle_id=castle.id)
    castle_items: List['CastleItems'] = castle.castle_items
    l_items = [f'{castle_item.item.emoji}{castle_item.item.name}: 0' for castle_item in castle_items]
    castle_workers: List['CastleWorkers'] = castle.castle_workers
    l_workers = [f'{castle_worker.worker.emoji}{castle_worker.worker.name}: 0' for castle_worker in castle_workers]
    castle_soldiers: List['CastleSoldiers'] = castle.castle_soldiers
    l_soldiers = [f'{castle_soldier.soldier.emoji}{castle_soldier.soldier.name}: 0' for castle_soldier in
                  castle_soldiers]
    castle_buildings: List[CastleBuildings] = castle.castle_buildings
    l_building = [f'[{castle_building.building.emoji}] {castle_building.building.name}: 0' for castle_building in
                  castle_buildings]
    castle_camps: List[CastleCamps] = castle.castle_camps
    l_camps = [f'[{castle_camp.camp.emoji}]- {castle_camp.camp.name}: 0' for castle_camp in castle_camps]
    l_camps.extend(l_building)
    l_camps.extend(l_workers)
    l_camps.extend(l_soldiers)
    l_camps.extend(l_items)
    l_camps.append('|🏰|- castle: 0 ')
    form = '\n'.join(l_camps)
    buttons = [
        [types.KeyboardButton(text='back')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer('.از فرم زیر برای اپ استفاده کنید 📌', reply_markup=reply_markup)
    await message.answer(form)
    await state.set_state(CastleUpStates.choose_part_of_update)


@router.message(CastleUpStates.choose_part_of_update)
async def perform_simple_up(message: types.Message, state: FSMContext, session: AsyncSession):
    form = message.text
    l_form = form.split('\n')
    castle_form = ''
    buildings_form = []
    items_form = []
    for up_lvl in l_form:
        if up_lvl.startswith('['):
            buildings_form.append(up_lvl)
        elif up_lvl.startswith('|'):
            castle_form = up_lvl
        else:
            items_form.append(up_lvl)
    up_buildings_dict = {}
    up_camps_dict = {}
    try:
        for building_up in buildings_form:
            name_building, amount_up = building_up.split(':')
            name_building = name_building[4:].strip()
            amount_up = int(amount_up)
            if amount_up == 0:
                continue
            print(name_building, amount_up)
            q = await session.execute(select(Building.id).filter(Building.name == name_building))
            building_id = q.scalar_one_or_none()
            if building_id:
                up_buildings_dict[building_id] = amount_up
            else:
                q = await session.execute(select(Camp.id).filter(Camp.name == name_building))
                camp_id = q.scalar_one_or_none()
                if camp_id:
                    up_camps_dict[camp_id] = amount_up
                else:
                    raise NoResultFound(f'هیچ ساختمانی با نام {name_building} پیدا نشد ')
    except (IndexError, ValueError, NoResultFound):
        await message.answer('|❌|- از فرم به درستی استفاده کنید لطفا.')
        await gm_panel(message, state)
    up_items_dict = {}
    up_workers_dict = {}
    up_soldiers_dict = {}
    try:
        for item_up in items_form:
            name_item, amount_item = item_up.split(':')
            name_item = name_item[1:].strip()
            amount_item = int(amount_item)
            if amount_item == 0:
                continue
            q = await session.execute(select(Item.id).filter(Item.name == name_item.strip()))
            item_id = q.scalar_one_or_none()
            if item_id:
                up_items_dict[item_id] = amount_item
            else:
                q = await session.execute(select(Worker.id).filter(Worker.name == name_item.strip()))
                worker_id = q.scalar_one_or_none()
                if worker_id:
                    up_workers_dict[worker_id] = amount_item
                else:
                    query = await session.execute(select(Soldier.id).filter(Soldier.name == name_item))
                    soldier_id = query.scalar_one_or_none()
                    print(soldier_id)
                    if soldier_id:
                        up_soldiers_dict[soldier_id] = amount_item
                    else:
                        raise NoResultFound(f'هیچ ایتمی با نام {name_item} پیدا نشد ')
    except (IndexError, ValueError, NoResultFound):
        await message.answer('|❌|- از فرم به درستی استفاده کنید لطفا.')
        await gm_panel(message, state)
    data = await state.get_data()
    castle_id = data['castle_id']
    if up_buildings_dict:
        for building_id, amount in up_buildings_dict.items():
            q = await session.execute(select(CastleBuildings).filter(CastleBuildings.castle_id == castle_id,
                                                                     CastleBuildings.building_id == building_id))
            castle_building = q.scalar_one()
            castle_building.level_building += amount
    if up_camps_dict:
        for camp_id, amount in up_camps_dict.items():
            q = await session.execute(
                select(CastleCamps).filter(CastleCamps.camp_id == camp_id, CastleCamps.castle_id == castle_id))
            castle_camp = q.scalar_one()
            castle_camp.level_camp += amount
    if up_items_dict:
        for item_id, amount in up_items_dict.items():
            q = await session.execute(
                select(CastleItems).filter(CastleItems.item_id == item_id, CastleItems.castle_id == castle_id))
            castle_item = q.scalar_one()
            castle_item.value_amount += amount
    if up_workers_dict:
        for worker_id, amount in up_workers_dict.items():
            q = await session.execute(select(CastleWorkers).filter(CastleWorkers.worker_id == worker_id,
                                                                   CastleWorkers.castle_id == castle_id))
            castle_worker = q.scalar_one()
            castle_worker.value_amount += amount
    if up_soldiers_dict:
        for soldier_id, amount in up_soldiers_dict.items():
            q = await session.execute(select(CastleSoldiers).filter(CastleSoldiers.soldier_id == soldier_id,
                                                                    CastleSoldiers.castle_id == castle_id))
            castle_soldier = q.scalar_one()
            castle_soldier.value_amount += amount
    amount_castle_up = int(castle_form.split(':')[1].strip())
    q = await session.execute(select(Castle).filter(Castle.id == castle_id))
    castle = q.unique().scalar_one()
    castle.level += amount_castle_up
    await session.commit()
    await message.answer('✅ اپدیت با موفقیت انجام شد.')
    await gm_panel(message, state)


@router.message(lambda message: message.text == '|💸|- مدیریت دارایی', IsAdmin(async_session_maker=async_session_maker))
async def asset_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='|🪨|- مدیریت ایتم')],
        [types.KeyboardButton(text='|🧍🏻|- مدیریت شخصیت ها')],
        [types.KeyboardButton(text='|⚔️|- مدیریت سرباز ها')],
        [types.KeyboardButton(text='|🏕|- مدیریت کمپ ها نظامی')],
        [types.KeyboardButton(text='|🏢|- مدیریت ساختمان های اقتصادی')],
        [types.KeyboardButton(text='🔙')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.reply('|🪙|-  به بخش  مدیریت دارایی  خوش امدید. لطفا از منوی زیر عملیات مد نظر خود را انتخاب کنید.',
                        reply_markup=keyboard)
    await state.set_state(AssetPanelStates.choose_action_for_asset)


@router.message(lambda message: message.text == '|⚔️|- مدیریت سرباز ها', AssetPanelStates.choose_action_for_asset)
async def soldier_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='🏇🏻 افزودن سرباز')],
        [types.KeyboardButton(text='❌ حذف سرباز')],
        [types.KeyboardButton(text='🔙')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.reply('📘 به بخش مدیریت سربازها ها خوش امدید. لطفا از منوی زیر عملیات مورد نظر خود را انتخاب کنید',
                        reply_markup=keyboard)
    await state.set_state(AssetPanelStates.enter_soldier_panel)


@router.message(lambda message: message.text == '❌ حذف سرباز')
async def remove_a_soldier(message: types.Message, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(Soldier.name))
    soldiers = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=soldier, callback_data=soldier)] for soldier in soldiers
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='cancel_soldier_delete')])
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer(' سرباز مدنظر خود را  برای حذف انتخا کنید 📌', reply_markup=reply_markup)
    await state.set_state(AssetPanelStates.choose_soldier_for_delete)


@router.callback_query(AssetPanelStates.choose_soldier_for_delete)
async def ask_for_confirm_delete_soldier(callback_data: types.CallbackQuery, session: AsyncSession, state: FSMContext):
    soldier_name = callback_data.data
    if soldier_name == 'cancel_soldier_delete':
        await callback_data.message.edit_text('🎭 حذف سرباز لغو شد')
        await soldier_panel(callback_data.message, state)
        return
    await state.update_data(soldier_name=soldier_name)
    buttons = [
        [types.InlineKeyboardButton(text='✅', callback_data='confirm_delete_soldier')],
        [types.InlineKeyboardButton(text='❌', callback_data='cancel_soldier_delete')]
    ]
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback_data.message.edit_text(f'📌 ایا حذف ایتم {soldier_name} را تایید میکنید؟', reply_markup=reply_markup)
    await state.set_state(AssetPanelStates.ask_for_confirm_soldier_delete)


@router.callback_query(AssetPanelStates.ask_for_confirm_soldier_delete)
async def perform_soldier_delete(callback_data: types.CallbackQuery, session: AsyncSession, state: FSMContext):
    if callback_data.data == 'cancel_soldier_delete':
        await callback_data.message.edit_text('حذف سرباز لغو شد 📌')
        await soldier_panel(callback_data.message, state)
        return
    data = await state.get_data()
    soldier_name = data['soldier_name']
    q = await session.execute(select(Soldier).filter(Soldier.name == soldier_name))
    soldier = q.scalar_one_or_none()
    await session.delete(soldier)
    await session.commit()
    await callback_data.message.edit_text(f'سرباز {soldier.name} با موفقیت حذف شد ✅')
    await soldier_panel(callback_data.message, state)


@router.message(lambda message: message.text == '🔙', AssetPanelStates.enter_soldier_panel)
async def back_to_panel_from_soldier_panel(message: types.Message, state: FSMContext):
    await asset_panel(message, state=state)


@router.message(lambda message: message.text == '🏇🏻 افزودن سرباز', AssetPanelStates.enter_soldier_panel)
async def add_new_soldier(message: types.Message, state: FSMContext):
    await message.reply(
        "📌 دقت داشته باشید که هیچ تغییری در فرم صورت نگیرد و تنها درون "" ها مقدار مد نظر خود را قرار بدهید.از فرم زیر برای وارد کردن اطلاعات اولیه سرباز جدید استفاده کنید")
    buttons = [
        [types.KeyboardButton(text='|🔙|- برگشت')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.answer("""
    نام انگلیسی: "ninja" 
    ایموجی سرباز: "🥷" 
    نام نمایشی سرباز: "نینجا" """, reply_markup=keyboard)
    await state.set_state(AssetPanelStates.add_new_soldier)


@router.message(AssetPanelStates.add_new_soldier)
async def get_basic_info_soldier(message: types.Message, state: FSMContext):
    if message.text == '🔙':
        await soldier_panel(message, state)
        return
    form = message.text
    try:
        new_soldier_info = form.split('\n')
        name_soldier = new_soldier_info[0].split('"')[1]
        emoji_soldier = new_soldier_info[1].split('"')[1]
        verbose_name = new_soldier_info[2].split('"')[1]
        await state.update_data(emoji_soldier=emoji_soldier, name_soldier=name_soldier, verbose_name=verbose_name)
        await message.answer(f""" |🐦‍🔥|- اطلاعات ایتم شما:
              {name_soldier}, {emoji_soldier}, {verbose_name}""")
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
        await message.reply("""📌 در این مرحله اطلاعات کلیدی سرباز جدید را وارد کنید.
مقدار اولیه: وقتی قلعه جدیدی ساخته میشود مقدار این سرباز در دارایی پلیر این عدد خواهد بود.
ضریب: این ضریب قدرت ان سرباز هست که سیستمش به عهده خود شماست، توجه داشته باشید که این ضریب در رده بندی قوی ترین ارتش و ... تاثیر دارد 
فضای کشتی: میزان فضایی که این سرباز در کشتی ها تصرف میکند.""")
        await message.answer("""
مقدار اولیه: 0 
ضریب: 12
فضای کشتی: 2
        """, reply_markup=keyboard)
        await state.set_state(AssetPanelStates.enter_soldier_datas)
    except (IndexError, KeyError, ValueError):
        await message.answer("""❌ لطفا از فرم به درستی استفاده کنید و هیج جیزی به ان اضافه نکنید""")
        await soldier_panel(message, state)


@router.message(AssetPanelStates.enter_soldier_datas)
async def get_soldier_datas(message: types.Message, state: FSMContext):
    if message.text == '🔙':
        await soldier_panel(message, state)
        return
    form = message.text
    try:
        new_soldier_info = form.split('\n')
        defalut_value = int(new_soldier_info[0].split(':')[1].strip())
        coefficient = int(new_soldier_info[1].split(':')[1].strip())
        boat_space = int(new_soldier_info[2].split(':')[1].strip())
        print(defalut_value, coefficient, boat_space)
        await state.update_data(defalut_value=defalut_value, coefficient=coefficient, boat_space=boat_space)
        buttons = [
            [types.InlineKeyboardButton(text='❌', callback_data='not_exchangable_soldier')],
            [types.InlineKeyboardButton(text='✅', callback_data='exchangable_soldier')],
            [types.InlineKeyboardButton(text='🔙', callback_data='go_back_to_soldier_panel')],
        ]
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await message.reply('📌 ایا این سرباز قابل تجارت است؟', reply_markup=keyboard)
        await state.set_state(AssetPanelStates.enter_is_exchangable_soldier)
    except (IndexError, KeyError, ValueError):
        await message.answer("""❌ لطفا از فرم به درستی استفاده کنید و هیج جیزی به ان اضافه نکنید""")
        await soldier_panel(message, state)


@router.callback_query(AssetPanelStates.enter_is_exchangable_soldier)
async def get_is_exchangable_soldier(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'go_back_to_soldier_panel':
        await soldier_panel(callback.message, state)
        return
    if callback.data == 'not_exchangable_soldier':
        is_exchangable_soldier = False
    else:
        is_exchangable_soldier = True
    data = await state.get_data()
    emoji_soldier = data['emoji_soldier']
    name = data['name_soldier']
    verbose_name = data['verbose_name']
    defalut_value = data['defalut_value']
    coefficient = data['coefficient']
    boat_space = data['boat_space']
    try:
        new_soldier = Soldier(name=name, emoji=emoji_soldier, verbose_name=verbose_name, default_value=defalut_value,
                              coefficient=coefficient, boat_space=boat_space, is_exchangable=is_exchangable_soldier)
        session.add(new_soldier)
        await session.commit()
        await state.update_data(soldier_id=new_soldier.id)
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
        q = await session.execute(select(Item))
        items = q.scalars().all()
        l_items = [f'{item.emoji} {item.verbose_name}: 0' for item in items]
        text_items = '\n'.join(l_items)
        await callback.message.answer(
            f"""📌 {verbose_name} چه ایتم هایی را مصرف میکند؟(در صورتی که ایتمی ازین لیست را مصرف نمیکند ان را حذف کنید)""",
            reply_markup=keyboard)
        await callback.message.answer(text_items)
        await state.set_state(AssetPanelStates.enter_soldier_consumes)
    except IntegrityError:
        await callback.message.answer('❌ این سرباز از قبل وجود دارد')
        await worker_panel(callback.message, state)


@router.message(AssetPanelStates.enter_soldier_consumes)
async def get_soldier_consumes(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await soldier_panel(message, state)
        return
    data = await state.get_data()
    soldier_id = data['soldier_id']
    form = message.text
    items = form.split('\n')
    soldier_available_consumes = {}
    for consume_item in items:
        item_name, amount = consume_item.split(':')
        item_name = item_name[1:].strip()
        try:
            q = await session.execute(select(Item).filter(Item.verbose_name == item_name))
            found_item = q.scalar_one()
            amount = int(amount)
            if amount == 0:
                continue
            elif amount < 0:
                q = await session.execute(select(Soldier).filter(Soldier.id == soldier_id))
                soldier = q.scalar_one()
                await session.delete(soldier)
                await session.commit()
                await message.answer('عدد باید از صفر بزرگتر باشد')
            soldier_available_consumes[found_item.id] = amount
        except NoResultFound:
            await message.reply(
                '❌ حداقل یکی از ایتم هایی که برای مصرف سرباز وارد کرده اید وجود ندارد لطفا دوباره امتحان کنید.')
            q = await session.execute(select(Soldier).filter(Soldier.id == soldier_id))
            soldier = q.scalar_one()
            await session.delete(soldier)
            await session.commit()
            await asset_panel(message, state)
            return
        except ValueError:
            await message.reply('❌ مقدار مصرفی ایتم باید عددی باشد لطفا دوباره امتحان کنید')
            q = await session.execute(select(Soldier).filter(Soldier.id == soldier_id))
            soldier = q.scalar_one()
            await session.delete(soldier)
            await session.commit()
            await asset_panel(message, state)
            return
    if soldier_available_consumes:
        for soldier_item_id in soldier_available_consumes.keys():
            try:
                new_soldier_item_consume = SoldierConsumes(soldier_id=soldier_id, item_id=soldier_item_id,
                                                     amount=soldier_available_consumes[soldier_item_id])
                session.add(new_soldier_item_consume)
                await session.commit()

            except IntegrityError:
                await message.reply('❌ شما از یک ایتم بیش از یکبار در این مرحله استفاده کرده اید')
                q = await session.execute(select(Soldier).filter(Soldier.id == soldier_id))
                soldier = q.scalar_one()
                await session.delete(soldier)
                await session.commit()
                await asset_panel(message, state)
        q = await session.execute(select(Castle.id))
        castles =q.unique().scalars().all()
        for castle in castles:
            castle_soldier = CastleSoldiers(castle_id=castle, soldier_id=soldier_id,value_amount=soldier.default_value)
            session.add(castle_soldier)
            await session.commit()
        await message.answer('سرباز مدنظر شما با موفقیت ساخته شد ✅')
        await soldier_panel(message, state)


@router.message(lambda message: message.text == '🔙', AssetPanelStates.choose_action_for_asset)
async def return_to_gp(message: types.Message, state: FSMContext):
    await gm_panel(message, state)


@router.message(lambda message: message.text == '|🧍🏻|- مدیریت شخصیت ها', AssetPanelStates.choose_action_for_asset)
async def worker_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='👷 افزودن شخصیت')],
        [types.KeyboardButton(text='❌ حذف شخصیت')],
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.reply('📘 به بخش مدیریت شخصیت ها خوش امدید. لطفا از منوی زیر عملیات مورد نظر خود را انتخاب کنید',
                        reply_markup=reply_markup)
    await state.set_state(AssetPanelStates.enter_worker_panel)


@router.message(lambda message: message.text == '🔙', AssetPanelStates.enter_worker_panel)
async def return_to_asset_panel_from_worker(message: types.Message, state: FSMContext):
    await asset_panel(message, state)


@router.message(lambda message: message.text == '❌ حذف شخصیت', AssetPanelStates.enter_worker_panel)
async def choose_worker_for_remove(message: types.Message, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(Worker.name))
    workers = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=f'{worker}', callback_data=str(worker))] for worker in workers
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='back_from_worker_removee')])
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer('⁉️ کدام یک از شخصیت ها را میخواهید حذف کنید', reply_markup=reply_markup)
    await state.set_state(AssetPanelStates.choose_worker_for_remove)


@router.callback_query(AssetPanelStates.choose_worker_for_remove)
async def ask_for_confirm_remove(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'back_from_worker_removee':
        await asset_panel(callback.message, state)
        await callback.message.delete()
        return
    name_worker = callback.data
    await state.update_data(name=name_worker)
    buttons = [
        [types.InlineKeyboardButton(text='❌', callback_data="dont_confirm_remove_worker_completely")],
        [types.InlineKeyboardButton(text='✅', callback_data='confirm_remove_worker_completely')]
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text(f'⁉️ ایا حذف شخصیت {name_worker} را تایید میکنید', reply_markup=keyboard)
    await state.set_state(AssetPanelStates.ask_for_confirm_worker_remove)


@router.callback_query(AssetPanelStates.ask_for_confirm_worker_remove)
async def perform_worker_removal(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'dont_confirm_remove_worker_completely':
        await asset_panel(callback.message, state)
        await callback.message.edit_text("🌝 حذف شخصیت  کنسل شد")
        return
    data = await state.get_data()
    name_worker = data['name']
    q = await session.execute(select(Worker).filter_by(name=name_worker))
    worker = q.scalar_one_or_none()
    await session.delete(worker)
    await session.commit()
    await callback.message.edit_text(f'✅ شخصیت {name_worker} با موفقیت حذف شد')
    await worker_panel(callback.message, state)


@router.message(lambda message: message.text == '👷 افزودن شخصیت', AssetPanelStates.enter_worker_panel)
async def make_new_worker(message: types.Message, state: FSMContext):
    await message.reply(
        "📌 دقت داشته باشید که هیچ تغییری در فرم صورت نگیرد و تنها درون "" ها مقدار مد نظر خود را قرار بدهید.از فرم زیر برای وارد کردن اطلاعات اولیه شخصیت جدید استفاده کنید")
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.answer("""
نام انگلیسی: "worker" 
ایموجی شخصیت: "👷" 
نام نمایشی شخصیت: "کارگر" """, reply_markup=keyboard)
    await state.set_state(AssetPanelStates.add_new_worker)


@router.message(AssetPanelStates.add_new_worker)
async def get_basic_info_for_new_worker(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await worker_panel(message, state)
        return
    form = message.text
    try:
        new_worker_info = form.split('\n')
        name_worker = new_worker_info[0].split('"')[1]
        emoji_worker = new_worker_info[1].split('"')[1]
        verbose_name = new_worker_info[2].split('"')[1]
        await state.update_data(emoji_worker=emoji_worker, name_worker=name_worker, verbose_name=verbose_name)
        await message.answer(f""" |🐦‍🔥|- اطلاعات ایتم شما:
            {name_worker}, {emoji_worker}, {verbose_name}""")
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
        await message.reply('📌 مقدار اولیه این شخصیت را وارد کنید', reply_markup=keyboard)
        await state.set_state(AssetPanelStates.enter_default_value_worker)
    except (IndexError, KeyError, ValueError, IntegrityError):
        await message.answer("""📌 لطفا از فرم به درستی استفاده کنید و هیج جیزی به ان اضافه نکنید""")
        await worker_panel(message, state)


@router.message(AssetPanelStates.enter_default_value_worker)
async def get_default_value_worker(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await worker_panel(message, state)
        return
    try:
        default_value = int(message.text)
        await state.update_data(default_value=default_value)
        buttons = [
            [types.InlineKeyboardButton(text='❌', callback_data='not_exchangable_worker')],
            [types.InlineKeyboardButton(text='✅', callback_data='exchangable_worker')],
            [types.InlineKeyboardButton(text='🔙', callback_data='go_back_to_worker_panel')],
        ]
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await message.reply('📌 ایا این شخصیت قابل تجارت است؟', reply_markup=keyboard)
        await state.set_state(AssetPanelStates.enter_is_exchangable_worker)
    except ValueError:
        await message.answer('📌 برای مقدار اولیه باید عدد کامل وارد کنید')
        await worker_panel(message, state)


@router.callback_query(AssetPanelStates.enter_is_exchangable_worker)
async def get_is_exchangable_worker(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'go_back_to_worker_panel':
        await worker_panel(callback.message, state)
        return
    if callback.data == 'not_exchangable_worker':
        is_exchangable_worker = False
    else:
        is_exchangable_worker = True
    data = await state.get_data()
    emoji_worker = data['emoji_worker']
    name_worker = data['name_worker']
    verbose_name = data['verbose_name']
    default_value = data['default_value']
    try:
        new_worker = Worker(name=name_worker, emoji=emoji_worker, verbose_name=verbose_name,
                            default_value=default_value, is_exchangable=is_exchangable_worker)
        session.add(new_worker)
        await session.commit()
        await state.update_data(worker_id=new_worker.id)
        await state.set_state(AssetPanelStates.enter_worker_consumes)
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
        q = await session.execute(select(Item))
        items = q.scalars().all()
        l_items = [f'{item.emoji} {item.verbose_name}: 0' for item in items]
        text_items = '\n'.join(l_items)
        await callback.message.answer(f"""📌 {verbose_name} چه ایتم هایی را مصرف میکند؟(در صورتی که ایتمی ازین لیست را مصرف نمیکند ان را حذف کنید)

        {text_items}""", reply_markup=keyboard)
        await state.set_state(AssetPanelStates.enter_worker_consumes)
    except IntegrityError:
        await callback.message.answer('❌ این شخصیت از قبل وجود دارد')
        await worker_panel(callback.message, state)


@router.message(AssetPanelStates.enter_worker_consumes)
async def get_worker_item_consumes(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await worker_panel(message, state)
        return
    data = await state.get_data()
    worker_id = data['worker_id']
    form = message.text
    l_items = form.split('\n')
    item_consumes = {}
    for ver_item in l_items:
        name_item, amount = ver_item.split(':')
        name_item = name_item[1:].strip()
        if int(amount) == 0:
            continue
        elif int(amount) < 0:
            await message.answer('از عدد منفی استفاده نکنید.')
            await worker_panel(message, state)
        try:
            q = await session.execute(select(Item).filter(Item.verbose_name == name_item))
            item = q.scalar_one()
            amount = int(amount)
            item_consumes[item.id] = amount
        except NoResultFound:
            await message.answer('❌ شما از ایتمی استفاده کرده اید که وجود ندارد.')
            await asset_panel(message, state)
            q = await session.execute(select(Worker).filter(Worker.id == worker_id))
            worker = q.scalar_one()
            await session.delete(worker)
            await session.commit()
            return
        except ValueError:
            await message.answer('❌ مقدار مصرف باید یک عدد کامل باشد.')
            q = await session.execute(select(Worker).filter(Worker.id == worker_id))
            worker = q.scalar_one()
            await session.delete(worker)
            await session.commit()
            return
    q = await session.execute(select(Worker).filter(Worker.id == worker_id))
    worker = q.scalar_one()
    if item_consumes:
        for item_id in item_consumes.keys():
            try:
                new_worker_consume = WorkerConsumes(worker_id=worker_id, item_id=item_id, amount=item_consumes[item_id])
                session.add(new_worker_consume)
            except (IntegrityError):
                await message.reply(' از ایتم تکراری استفاده نکنید')
                await session.delete(worker)
                await session.commit()
                return
        q = await session.execute(select(Castle.id))
        castles = q.scalars().all()
        for castle in castles:
            castle_worker = CastleWorkers(castle_id=castle,worker_id=worker_id,value_amount=worker.default_value)
            session.add(castle_worker)
            await session.commit()
        await session.commit()
        await message.reply('✅ شخصیت جدید با موفقیت ساخته شد')
        await worker_panel(message, state)


@router.message(lambda message: message.text == '|🪨|- مدیریت ایتم', AssetPanelStates.choose_action_for_asset)
async def item_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='|🧱|- افزودن ایتم')],
        [types.KeyboardButton(text='|❌|- حذف ایتم')],
        [types.KeyboardButton(text='|🔙|- برگشت')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.reply('|⚒️|- عملیات مد نظر را انتخاب کنید', reply_markup=keyboard)
    await state.set_state(AssetPanelStates.enter_item_panel)


@router.message(lambda message: message.text == '|🔙|- برگشت', AssetPanelStates.enter_item_panel)
async def back_from_item_panel(message: types.Message, state: FSMContext):
    await asset_panel(message, state)


@router.message(lambda message: message.text == '|❌|- حذف ایتم', AssetPanelStates.enter_item_panel)
async def remove_item_panel(message: types.Message, state: FSMContext, session: AsyncSession):
    try:
        q = await session.execute(select(Item))
        items = q.scalars().all()
        buttons = [
            [types.InlineKeyboardButton(text=item.name, callback_data=item.name)] for item in items
        ]
        buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='back_from_item_removal')])
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await message.reply('🌱 ایتمی که قصد حذف ان را دارید انتخاب کنید', reply_markup=keyboard)
        await state.set_state(AssetPanelStates.choose_item_for_remove)
    except NoResultFound:
        await message.answer(' هیج ایتمی وجود ندارد')
        await gm_panel(message, state)


@router.callback_query(AssetPanelStates.choose_item_for_remove)
async def ask_for_confirm_item_remove(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'back_from_item_removal':
        await gm_panel(callback.message, state)
        await callback.message.delete()
        return
    item_name = callback.data
    await state.update_data(item_name=item_name)
    buttons = [
        [types.InlineKeyboardButton(text='❌', callback_data='dont_remove_item')],
        [types.InlineKeyboardButton(text='✅', callback_data='remove_item')],
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text(f'⁉️ ایا حذف {item_name} را تایید میکنید؟', reply_markup=keyboard)
    await state.set_state(AssetPanelStates.ask_for_confirm_item_remove)


@router.callback_query(AssetPanelStates.ask_for_confirm_item_remove)
async def perform_item_remove(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'dont_remove_item':
        await callback.message.delete()
        await gm_panel(callback.message, state)
    else:
        try:
            data = await state.get_data()
            item_name = data['item_name']
            q = await session.execute(select(Item).filter(Item.name == item_name))
            item = q.scalar_one_or_none()
            await session.delete(item)
            await session.commit()
            await callback.message.edit_text('✅ ایتم {} مدنظر با موفقیت حذف شد'.format(item_name))
        except Exception as e:
            await callback.message.edit_text(str(e))
            await gm_panel(callback.message, state)


@router.message(lambda message: message.text == '|🧱|- افزودن ایتم', AssetPanelStates.enter_item_panel)
async def add_new_item_panel(message: types.Message, state: FSMContext):
    buttons = [
        [types.KeyboardButton(text='|🔙|- برگشت')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.reply("""
    |🔅|- از فرم زیر برای ساخت ایتم جدید استفاده کنید. دقت داشته باشید که هیچ تغییری در فرم صورت نگیرد و تنها درون "" ها مقدار مد نظر خود را قرار بدهید.""")
    await message.answer("""
    ایموجی:  "🌝"
  انگلیسی نام ایتم: "X"
 نام نمایش ایتم:  "اهن"                    
    """, reply_markup=keyboard)
    await state.set_state(AssetPanelStates.add_new_item)


@router.message(AssetPanelStates.add_new_item)
async def enter_defalut_value_for_item(message: types.Message, state: FSMContext):
    if message.text == '|🔙|- برگشت':
        await item_panel(message, state)
        return
    form = message.text
    try:
        new_item_info = form.split('\n')
        emoji_item = new_item_info[0].split('"')[1]
        name_item = new_item_info[1].split('"')[1]
        verbose_name = new_item_info[2].split('"')[1]
        await state.update_data(emoji_item=emoji_item, name_item=name_item, verbose_name=verbose_name)
        await message.answer(f""" |🐦‍🔥|- اطلاعات ایتم شما:
        {name_item}, {emoji_item}, {verbose_name}""")
        buttons = [
            [types.KeyboardButton(text='|🔙|- برگشت')]
        ]
        keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
        await message.reply(f"|📌|- مقدار اولیه {verbose_name} را وارد کنید ", reply_markup=keyboard)
        await state.set_state(AssetPanelStates.enter_default_value_item)
    except (IndexError, ValueError, KeyError):
        await message.reply('|❌|- لطفا از فرم درست استفاده کنید')
        await item_panel(message, state)


@router.message(AssetPanelStates.enter_default_value_item)
async def enter_is_exchangable_item(message: types.Message, state: FSMContext):
    if message.text == '|🔙|- برگشت':
        await item_panel(message, state)
        return
    try:
        default_item = int(message.text)
        await state.update_data(default_item=default_item)
        buttons = [
            [types.InlineKeyboardButton(text='❌', callback_data='not_exchangable')],
            [types.InlineKeyboardButton(text='✅', callback_data='yes_exchangable')],
            [types.InlineKeyboardButton(text='🔙', callback_data='cancel_item_creation')],
        ]
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        await message.reply('|📌|- ایا این ایتم قابل مبادله است؟', reply_markup=keyboard)
        await state.set_state(AssetPanelStates.enter_is_exchangable_item)

    except (ValueError, TypeError):
        await message.reply('|❌|-مقدار اولیه ایتم باید یک عدد باشد')
        await item_panel(message, state)


@router.callback_query(AssetPanelStates.enter_is_exchangable_item)
async def enter_confirmation_item(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'yes_exchangable':
        is_exchangable = True
        edit_msg = ' ‼️ ایتم قابل مبادله است '
    elif callback.data == 'cancel_item_creation':
        await item_panel(callback.message, state)
        await callback.message.delete()
        return
    else:
        is_exchangable = False
        edit_msg = 'ایتم قابل مبادله نیست ‼️ '
    await state.update_data(is_exchangable=is_exchangable)
    await callback.message.edit_text(edit_msg)
    buttons = [
        [types.KeyboardButton(text='❌')],
        [types.KeyboardButton(text='✅')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await bot.send_message(chat_id=callback.from_user.id, text='|⁉️|- ایا ساخت این ایتم را تایید میکنید.',
                           reply_markup=keyboard)
    await state.set_state(AssetPanelStates.confirm_item_creation)


@router.message(AssetPanelStates.confirm_item_creation)
async def perform_item_creation(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '❌':
        await message.answer('|📌|- ساخت ایتم کنسل شد')
        await item_panel(message, state)
        return
    elif message.text == '✅':
        data = await state.get_data()
        emoji_item = data['emoji_item']
        name_item = data['name_item']
        verbose_name = data['verbose_name']
        default_item = data['default_item']
        is_exchangable = data['is_exchangable']
        try:
            new_item = Item(emoji=emoji_item, name=name_item, verbose_name=verbose_name, default_value=default_item,
                            is_exchangable=is_exchangable)
            session.add(new_item)
            await session.commit()
            q = await session.execute(select(Castle.id))
            castles = q.scalars().all()
            for castle in castles:
                castle_item = CastleItems(castle_id=castle, item_id=new_item.id,value_amount=int(default_item))
                session.add(castle_item)
            await session.commit()
            await message.reply('|🪄|- ایتم جدید با موفقیت ساخته شد')
            await item_panel(message, state)
        except IntegrityError:
            await message.answer(f'❌ از قبل ایتمی با نام {verbose_name} ، {name_item} وجود دارد')
            await item_panel(message, state)


# realm panel code
@router.message(lambda msg: msg.text == '|🌴|- مدیریت اقلیم', IsAdmin(async_session_maker=async_session_maker))
async def realm_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='|❄️|- افزودن اقلیم')],
        [types.KeyboardButton(text='|❌|- حذف اقلیم')],
        [types.KeyboardButton(text='|🔙|- برگشت')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.reply('|📓|- عملیات مدنظر خود را انتخاب کنید', reply_markup=keyboard)
    await state.set_state(ControlRealmStates.choose_action_for_realm)


@router.message(lambda message: message.text == '|🔙|- برگشت', ControlRealmStates.choose_action_for_realm)
async def back_to_menu_from_realm(message: types.Message, state: FSMContext):
    await gm_panel(message, state=state)


@router.message(lambda message: message.text == '|❄️|- افزودن اقلیم', ControlRealmStates.choose_action_for_realm)
async def make_new_realm(message: types.Message, state: FSMContext):
    buttons = [
        [types.KeyboardButton(text='|🔙|- برگشت')]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.reply("""|🌲|- نام و ایموجی مدنظر خود را برای اقللیم جدید در فرم زیر وارد کنید
    
   ایموجی:  "🌝"
   نام اقلیم: "X"
    """, reply_markup=keyboard)
    await state.set_state(ControlRealmStates.enter_info_for_new_realm)


@router.message(ControlRealmStates.enter_info_for_new_realm)
async def save_new_realm(message: types.Message, state: FSMContext, session: AsyncSession):
    form = message.text
    try:
        list_info = form.split('\n')
        emoji = list_info[0].split('"')[1]
        name_realm = list_info[1].split('"')[1]
        new_realm = Realm(name=name_realm, emoji=emoji)
        session.add(new_realm)
        await session.commit()
        await message.reply("|🍁|- اقلیم جدید با موفقیت ساخته شد")
        await realm_panel(message=message, state=state)
    except (IndexError, ValueError, KeyError):
        await message.reply('|❌|-لطفا از فرم درست استفاده کنید')
        await realm_panel(message=message, state=state)
    except IntegrityError:
        await message.reply('|❌|- اقلیمی دیگر با همین نام وجود دارد')
        await realm_panel(message=message, state=state)


@router.message(lambda message: message.text == '|❌|- حذف اقلیم', ControlRealmStates.choose_action_for_realm)
async def choose_realm_for_removal(message: types.Message, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(Realm))
    realms = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=f'|{realm.emoji}|- {realm.name}', callback_data=f'{realm.name}')] for realm in
        realms
    ]
    buttons.append([types.InlineKeyboardButton(text='|🔙|- برگشت', callback_data='back_from_realm_removal')])
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.reply('|⁉️|- اقلیم مدنظر خود را برای حذف انتخاب کنید', reply_markup=keyboard)
    await state.set_state(ControlRealmStates.choose_realm_for_delete)


@router.callback_query(ControlRealmStates.choose_realm_for_delete)
async def perform_realm_removal(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'back_from_realm_removal':
        await callback.message.edit_text('|👾|- به پنل اقلیم بازگشتید')
        await realm_panel(message=callback.message, state=state)
        return
    realm_name = callback.data
    buttons = [
        [types.InlineKeyboardButton(text='|✅|- تایید', callback_data=f'accept_for_removal_realms')],
        [types.InlineKeyboardButton(text='|❌|- لغو', callback_data=f'reject_for_removal_realms')]
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text(f'|⁉️|- مطمعن هستید؟ {realm_name}  ایا از حذف اقلیم', reply_markup=keyboard)
    await state.update_data(realm_name=realm_name)
    await state.set_state(ControlRealmStates.accept_or_reject_realm_realm_removal)


@router.callback_query(ControlRealmStates.accept_or_reject_realm_realm_removal)
async def finish_realm_removal(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    if callback.data == 'reject_for_removal_realms':
        await callback.message.edit_text('|❌|- حذف اقلیم لغو شد')
        await realm_panel(message=callback.message, state=state)
        return
    realm_name = data['realm_name']
    q = await session.execute(select(Realm).filter(Realm.name == realm_name))
    realm = q.scalar_one_or_none()
    try:
        await session.delete(realm)
        await session.commit()
        await callback.message.edit_text(f'|✅|- با موفقیت حذف شد {realm_name} اقلیم')
        await realm_panel(message=callback.message, state=state)
    except Exception as error:
        logging.error(str(error))


@router.message(lambda message: message.text == 'photo')
async def get_photo_file_id(message:types.Message,state: FSMContext):
    await message.answer('send')
    await state.set_state(SendPhotoStates.send_photo)
@router.message(SendPhotoStates.send_photo)
async def send_photo(message: types.Message):
    photo = message.photo[-1].file_id
    await message.reply(photo)
