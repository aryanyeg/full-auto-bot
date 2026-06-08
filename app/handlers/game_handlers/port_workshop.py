import json

from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, desc, update
from sqlalchemy.exc import NoResultFound, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only

from app.bot_db.db import async_session_maker
from app.bot_db.models import PortUpgradeCost, Item, Realm, Boat, Worker, PortUpgradeWorkerCost, WorkshopUpgradeCost, \
    WarTool, WorkShopWorkerUpgradeCost, CastleUpgradeCost, OtherLimitation, Castle, CastleWarTool, CastleBoat
from app.filters import IsAdmin
from app.handlers.game_handlers.game_panel import gm_panel
from app.handlers.game_handlers.states import PortWorkShopStates
from app.handlers.user_handlers.states import PlayerPanelStates

router = Router()


@router.message(lambda message: message.text == '|🛥️|- مدیریت بندر', IsAdmin(async_session_maker=async_session_maker))
async def port_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='افزودن لول اسکله')],
        [types.KeyboardButton(text='ست محدودیت')],
        [types.KeyboardButton(text='افزودن کشتی')],
        [types.KeyboardButton(text='حذف کشتی')],
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                             resize_keyboard=True)
    await message.answer('بخش مدنظر خود را انتخاب کنید', reply_markup=reply_markup)
    await state.set_state(PortWorkShopStates.enter_port_panel)


@router.message(PortWorkShopStates.enter_port_panel)
async def action_port_panel(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await gm_panel(message, state)
        return
    elif message.text == 'ست محدودیت':
        await message.answer('محدودیت اسکله را وارد کنید برای هر لول قلعه')
        q = await session.execute(
            select(CastleUpgradeCost.castle_level).order_by(desc(CastleUpgradeCost.castle_level)).limit(1))
        last_castle_level = q.scalar_one_or_none()
        l_form = []
        for i in range(1, last_castle_level + 1):
            l_form.append(f'{i} : 0')
        form = '\n'.join(l_form)
        await message.answer(form)
        await state.set_state(PortWorkShopStates.enter_port_limit)
    elif message.text == 'افزودن لول اسکله':
        adding_level = 1
        q = await session.execute(
            select(PortUpgradeCost.port_level).order_by(desc(PortUpgradeCost.port_level)).limit(1))
        last_port_level = q.scalar_one_or_none()
        if last_port_level:
            adding_level = last_port_level + 1
        await state.update_data(port_level=adding_level)
        q = await session.execute(select(Item).options(load_only(Item.name)))
        items = q.scalars().all()
        l_form = [f'{item.name}: 0' for item in items]
        q = await session.execute(select(Worker).options(load_only(Worker.name)))
        workers = q.scalars().all()
        l_w_form = [f'{worker.name}: 0' for worker in workers]
        l_form.extend(l_w_form)
        form = '\n'.join(l_form)
        await message.answer(f'هستید هزینه ارتقای ان را وارد کنید {adding_level} شما درحال اضافه کردن لول اسکله ')
        await message.answer(form)
        await state.set_state(PortWorkShopStates.make_new_port_level)
    elif message.text == 'افزودن کشتی':
        buttons = [
            [types.KeyboardButton(text='back')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                                 resize_keyboard=True)
        await message.answer('از فرم زیر برای ساخت کشتی جدید استفاده کنید.')
        form = """
        نام ایتم: الوار چوبی
        ایموجی ایتم: 👨‍🏭
        مقدار اولیه ایتم در دارایی کاربر: 5
        حداکثر سربازی که میتوان در کشتی قرار داد: 0
        در این لول بندر قابل ساخت میشود: 1
        """
        await message.answer('اطلاعات اولیه کشتی جدید را وارد کنید.')
        await message.answer(form, reply_markup=reply_markup)
        await state.set_state(PortWorkShopStates.get_basic_info_boat)

    elif message.text == 'حذف کشتی':
        q = await session.execute(select(Boat.name))
        boats = q.scalars().all()
        buttons = [
            [types.KeyboardButton(text=f'{boat}')] for boat in boats
        ]
        buttons.append([types.KeyboardButton(text='back')])
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                                 resize_keyboard=True)
        await message.answer('کدام را میخواهید حذف کنید؟', reply_markup=reply_markup)
        await state.set_state(PortWorkShopStates.choose_boat_to_remove)


@router.message(PortWorkShopStates.enter_port_limit)
async def port_limit(message: types.Message, state: FSMContext, session: AsyncSession):
    form = message.text
    try:
        l_form = form.split('\n')
        dict_data = {}
        for data in l_form:
            castle_level, limit = data.split(':')
            castle_level = int(castle_level.strip())
            limit = int(limit.strip())
            dict_data[castle_level] = limit
        try:
            new_limit = OtherLimitation(name_limitaion='port_limit', limitaion=json.dumps(dict_data))
            session.add(new_limit)
            await session.commit()
        except IntegrityError:
            await session.rollback()
            q = await session.execute(
                select(OtherLimitation).filter(OtherLimitation.name_limitaion == 'port_shop_limit'))
            lmt = q.scalar_one()
            await session.delete(lmt)
            await session.commit()
            new_limit = OtherLimitation(name_limitaion='port_limit', limitaion=json.dumps(dict_data))
            session.add(new_limit)
            await session.commit()
        await message.answer('ست شد')
        await gm_panel(message, state)
    except (IndexError, ValueError) as e:
        await message.answer('wrong form')
        await state.clear()
        await gm_panel(message, state)


@router.message(PortWorkShopStates.choose_boat_to_remove)
async def remove_boat(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == 'back':
        await port_panel(message, state)
        return
    boat_name = message.text
    q = await session.execute(select(Boat).where(Boat.name == boat_name))
    boat = q.scalar_one_or_none()
    await session.delete(boat)
    await session.commit()
    await message.answer('حذف شد')
    await port_panel(message, state)


@router.message(PortWorkShopStates.get_basic_info_boat)
async def check_basic_info(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == 'back':
        await port_panel(message, state)
        return
    form = message.text
    l_form = form.split('\n')
    try:
        item_name = l_form[0].split(':')[1].strip()
        emoji = l_form[1].split(':')[1].strip()
        default_amount = int(l_form[2].split(':')[1].strip())
        maximum = int(l_form[3].split(':')[1].strip())
        port_level = int(l_form[4].split(':')[1].strip())
    except (IndexError, ValueError):
        await message.answer('از قرم درست استفاده کنید')
        await port_panel(message, state)
        return
    await state.update_data(item_name=item_name, emoji=emoji, default_amount=default_amount, maximum=maximum,
                            port_level=port_level)
    q = await session.execute(select(Realm.name))
    realms = q.scalars().all()
    buttons = [
        [types.KeyboardButton(text=realm)] for realm in realms
    ]
    buttons.append([types.KeyboardButton(text='general')])
    buttons.append([types.KeyboardButton(text='back')])
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                             resize_keyboard=True)
    await message.answer("این کشتی مخصوص کدام اقلیم میباشد", reply_markup=reply_markup)
    await state.set_state(PortWorkShopStates.get_realm_boat)


@router.message(PortWorkShopStates.get_realm_boat)
async def check_realm_boat(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == 'back':
        await port_panel(message, state)
        return
    realm = message.text
    await state.update_data(realm=realm)
    q = await session.execute(select(Item.name))
    items = q.scalars().all()
    l_form = [f'{item}: 0' for item in items]
    form = '\n'.join(l_form)
    await message.answer('هزینه ساخت این کشتی چیست؟')
    buttons = [
        [types.KeyboardButton(text='back')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                             resize_keyboard=True)
    await message.answer(form, reply_markup=reply_markup)
    await state.set_state(PortWorkShopStates.get_creation_cost_boat)


@router.message(PortWorkShopStates.get_creation_cost_boat)
async def create_boat(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == 'back':
        await port_panel(message, state)
        return
    l_form = message.text.split('\n')
    create_boat_dict = {}
    try:
        for create_boat_cost in l_form:
            item_name, cost = create_boat_cost.split(':')
            item_name = item_name.strip()
            cost = int(cost.strip())
            if cost == 0:
                continue
            elif cost < 0:
                await message.answer('از اعداد مثبت استفاده کنید')
                await gm_panel(message, state)
                return
            q = await session.execute(select(Item.id).filter(Item.name == item_name))
            item_id = q.scalar_one()
            create_boat_dict[item_id] = cost
    except (IndexError, ValueError, NoResultFound):
        await message.answer('از فرم به درستی استفادع کنید')
        await gm_panel(message, state)
        return
    data = await state.get_data()
    item_name = data['item_name']
    emoji = data['emoji']
    default_amount = data['default_amount']
    maximum = data['maximum']
    port_level = data['port_level']
    realm = data['realm']
    new_boat = Boat(name=item_name, emoji=emoji, default_amount=default_amount, maximum_capacity=maximum,
                    creatable_at_port_level=port_level, realm=realm, boat_creation_cost=json.dumps(create_boat_dict))
    session.add(new_boat)
    await session.commit()
    q = await session.execute(select(Castle.id))
    castles_ids = q.scalars().all()
    for castles_id in castles_ids:
        castle_boat = CastleBoat(castle_id=castles_id, boat_id=new_boat.id)
        session.add(castle_boat)
    await session.commit()
    await message.answer('ساخته شد')


@router.message(PortWorkShopStates.make_new_port_level)
async def make_new_port_level(message: types.Message, state: FSMContext, session: AsyncSession):
    form = message.text
    try:
        l_form = form.split('\n')
        dict_cost = {}
        worker_dict_cost = {}
        for creation_cost in l_form:
            item_name, cost = creation_cost.split(':')
            item_name = item_name.strip()
            cost = int(cost.strip())
            if cost == 0:
                continue
            elif cost < 0:
                await message.answer('از اعداد مثبت استفاده کنید')
                await gm_panel(message, state)
                return
            q = await session.execute(select(Item.id).filter(Item.name == item_name))
            item_id = q.scalar_one_or_none()
            if item_id:
                dict_cost[item_id] = cost
            else:
                q = await session.execute(select(Worker.id).filter(Worker.name == item_name))
                worker_id = q.scalar_one()
                worker_dict_cost[worker_id] = cost
    except (IndexError, ValueError, NoResultFound):
        await message.answer('از فرم به درستی استفادع کنید')
        await gm_panel(message, state)
        return
    data = await state.get_data()
    port_level = data.get('port_level')
    new_cost = PortUpgradeCost(port_level=port_level, port_upgrade_cost=json.dumps(dict_cost))
    if worker_dict_cost:
        wnew_cost = PortUpgradeWorkerCost(port_level=port_level, port_upgrade_worker_cost=json.dumps(worker_dict_cost))
        session.add(wnew_cost)
    session.add(new_cost)
    await session.commit()
    await message.answer("ساخته شد")
    await port_panel(message, state)


@router.message(lambda message: message.text == '|🪖|- مدیریت کارگاه ادوات',
                IsAdmin(async_session_maker=async_session_maker))
async def workshop_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='افزودن لول کارگاه')],
        [types.KeyboardButton(text='ست محدودیت')],
        [types.KeyboardButton(text='افزودن ادوات')],
        [types.KeyboardButton(text='حذف ادوات')],
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                             resize_keyboard=True)
    await message.answer('بخش مدنظر خود را انتخاب کنید', reply_markup=reply_markup)
    await state.set_state(PortWorkShopStates.enter_work_shop)


@router.message(PortWorkShopStates.enter_work_shop)
async def action_workshop(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await gm_panel(message, state)
        return
    elif message.text == 'ست محدودیت':
        await message.answer('محدودیت کارگاخ را وارد کنید برای هر لول قلعه')
        q = await session.execute(
            select(CastleUpgradeCost.castle_level).order_by(desc(CastleUpgradeCost.castle_level)).limit(1))
        last_castle_level = q.scalar_one_or_none()
        l_form = []
        for i in range(1, last_castle_level + 1):
            l_form.append(f'{i} : 0')
        form = '\n'.join(l_form)
        await message.answer(form)
        await state.set_state(PortWorkShopStates.enter_work_shop_limit)
    elif message.text == 'افزودن لول کارگاه':
        adding_level = 1
        q = await session.execute(select(WorkshopUpgradeCost.level).order_by(desc(WorkshopUpgradeCost.level)).limit(1))
        last_port_level = q.scalar_one_or_none()
        if last_port_level:
            adding_level = last_port_level + 1
        await state.update_data(port_level=adding_level)
        q = await session.execute(select(Item).options(load_only(Item.name)))
        items = q.scalars().all()
        l_form = [f'{item.name}: 0' for item in items]
        q = await session.execute(select(Worker).options(load_only(Worker.name)))
        workers = q.scalars().all()
        l_w_form = [f'{worker.name}: 0' for worker in workers]
        l_form.extend(l_w_form)
        form = '\n'.join(l_form)
        await message.answer(
            f'هستید هزینه ارتقای ان را وارد کنید {adding_level} شما درحال اضافه کردن لول کارگاه ادوات ')
        await message.answer(form)
        await state.set_state(PortWorkShopStates.make_new_work_shop_level)
    elif message.text == 'افزودن ادوات':
        buttons = [
            [types.KeyboardButton(text='back')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                                 resize_keyboard=True)
        await message.answer('از فرم زیر برای ساخت ادوات جدید استفاده کنید.')
        form = """
        نام ایتم: الوار چوبی
        ایموجی ایتم: 👨‍🏭
        مقدار اولیه ایتم در دارایی کاربر: 5
        فضای اشغال شده در کشتی: 0
        در این لول بندر قابل ساخت میشود: 1
        """
        await message.answer('اطلاعات اولیه ادوات جدید را وارد کنید.')
        await message.answer(form, reply_markup=reply_markup)
        await state.set_state(PortWorkShopStates.get_basic_info_wartool)

    elif message.text == 'حذف ادوات':
        q = await session.execute(select(WarTool.name))
        wartools = q.scalars().all()
        buttons = [
            [types.KeyboardButton(text=f'{wartool}')] for wartool in wartools
        ]
        buttons.append([types.KeyboardButton(text='back')])
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                                 resize_keyboard=True)
        await message.answer('کدام را میخواهید حذف کنید؟', reply_markup=reply_markup)
        await state.set_state(PortWorkShopStates.choose_wartool_to_remove)


@router.message(PortWorkShopStates.choose_wartool_to_remove)
async def remove_boat(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == 'back':
        await port_panel(message, state)
        return
    boat_name = message.text
    q = await session.execute(select(WarTool).where(WarTool.name == boat_name))
    boat = q.scalar_one_or_none()
    await session.delete(boat)
    await session.commit()
    await message.answer('حذف شد')
    await workshop_panel(message, state)


@router.message(PortWorkShopStates.get_basic_info_wartool)
async def check_basic_info_w(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == 'back':
        await port_panel(message, state)
        return
    form = message.text
    l_form = form.split('\n')
    try:
        item_name = l_form[0].split(':')[1].strip()
        emoji = l_form[1].split(':')[1].strip()
        default_amount = int(l_form[2].split(':')[1].strip())
        boat_space = int(l_form[3].split(':')[1].strip())
        port_level = int(l_form[4].split(':')[1].strip())
    except (IndexError, ValueError):
        await message.answer('از قرم درست استفاده کنید')
        await port_panel(message, state)
        return
    await state.update_data(item_name=item_name, emoji=emoji, default_amount=default_amount, boat_space=boat_space,
                            port_level=port_level)
    q = await session.execute(select(Realm.name))
    realms = q.scalars().all()
    buttons = [
        [types.KeyboardButton(text=realm)] for realm in realms
    ]
    buttons.append([types.KeyboardButton(text='general')])
    buttons.append([types.KeyboardButton(text='back')])
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                             resize_keyboard=True)
    await message.answer("این کشتی مخصوص کدام اقلیم میباشد", reply_markup=reply_markup)
    await state.set_state(PortWorkShopStates.get_realm_wartool)


@router.message(PortWorkShopStates.get_realm_wartool)
async def check_realm_wartool(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == 'back':
        await workshop_panel(message, state)
        return
    realm = message.text
    await state.update_data(realm=realm)
    q = await session.execute(select(Item.name))
    items = q.scalars().all()
    l_form = [f'{item}: 0' for item in items]
    form = '\n'.join(l_form)
    await message.answer('هزینه ساخت این ادوات چیست؟')
    buttons = [
        [types.KeyboardButton(text='back')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, selective=True, one_time_keyboard=True,
                                             resize_keyboard=True)
    await message.answer(form, reply_markup=reply_markup)
    await state.set_state(PortWorkShopStates.get_creation_cost_wartool)


@router.message(PortWorkShopStates.get_creation_cost_wartool)
async def create_wartool(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == 'back':
        await port_panel(message, state)
        return
    l_form = message.text.split('\n')
    create_boat_dict = {}
    try:
        for create_boat_cost in l_form:
            item_name, cost = create_boat_cost.split(':')
            item_name = item_name.strip()
            cost = int(cost.strip())
            if cost == 0:
                continue
            elif cost < 0:
                await message.answer('از اعداد مثبت استفاده کنید')
                await gm_panel(message, state)
                return
            q = await session.execute(select(Item.id).filter(Item.name == item_name))
            item_id = q.scalar_one()
            create_boat_dict[item_id] = cost
    except (IndexError, ValueError, NoResultFound):
        await message.answer('از فرم به درستی استفادع کنید')
        await gm_panel(message, state)
        return
    data = await state.get_data()
    item_name = data['item_name']
    emoji = data['emoji']
    default_amount = data['default_amount']
    boat_space = data['boat_space']
    port_level = data['port_level']
    realm = data['realm']
    new_boat = WarTool(name=item_name, emoji=emoji, default_amount=default_amount, boat_space=boat_space,
                       creatable_at_work_shop_level=port_level, realm=realm,
                       war_tool_creation_cost=json.dumps(create_boat_dict))
    session.add(new_boat)
    try:
        await session.commit()
        q = await session.execute(select(Castle.id))
        castles_ids = q.scalars().all()
        for castles_id in castles_ids:
            castle_war_tool = CastleWarTool(castle_id=castles_id, wartool_id=new_boat.id, amount=default_amount)
            session.add(castle_war_tool)
        await session.commit()
        await message.answer('ساخته شد')
        await workshop_panel(message, state)
    except IntegrityError:
        await message.answer('کشتی با همین نام وجود دارد از نام دیگری استفاده کنید.')
        await gm_panel(message, state)
        return


@router.message(PortWorkShopStates.make_new_work_shop_level)
async def make_new_www_level(message: types.Message, state: FSMContext, session: AsyncSession):
    form = message.text
    try:
        l_form = form.split('\n')
        dict_cost = {}
        worker_dict_cost = {}
        for creation_cost in l_form:
            item_name, cost = creation_cost.split(':')
            item_name = item_name.strip()
            cost = int(cost.strip())
            if cost == 0:
                continue
            elif cost < 0:
                await message.answer('از اعداد مثبت استفاده کنید')
                await gm_panel(message, state)
                return
            q = await session.execute(select(Item.id).filter(Item.name == item_name))
            item_id = q.scalar_one_or_none()
            if item_id:
                dict_cost[item_id] = cost
            else:
                q = await session.execute(select(Worker.id).filter(Worker.name == item_name))
                worker_id = q.scalar_one()
                worker_dict_cost[worker_id] = cost
    except (IndexError, ValueError, NoResultFound):
        await message.answer('از فرم به درستی استفادع کنید')
        await gm_panel(message, state)
        return
    data = await state.get_data()
    port_level = data.get('port_level')
    new_cost = WorkshopUpgradeCost(level=port_level, workshop_creation_cost=json.dumps(dict_cost))
    if worker_dict_cost:
        wnew_cost = WorkShopWorkerUpgradeCost(level=port_level,
                                              workshop_creation_worker_cost=json.dumps(worker_dict_cost))
        session.add(wnew_cost)
    session.add(new_cost)
    await session.commit()
    await message.answer("ساخته شد")
    await workshop_panel(message, state)


@router.message(PortWorkShopStates.enter_work_shop_limit)
async def workshop_limit(message: types.Message, state: FSMContext, session: AsyncSession):
    form = message.text
    try:
        l_form = form.split('\n')
        dict_data = {}
        for data in l_form:
            castle_level, limit = data.split(':')
            castle_level = int(castle_level.strip())
            limit = int(limit.strip())
            dict_data[castle_level] = limit
        try:
            new_limit = OtherLimitation(name_limitaion='workshop_limit', limitaion=json.dumps(dict_data))
            session.add(new_limit)
            await session.commit()
        except IntegrityError:
            await session.rollback()
            q = await session.execute(
                select(OtherLimitation).filter(OtherLimitation.name_limitaion == 'workshop_limit'))
            lmt = q.scalar_one()
            await session.delete(lmt)
            await session.commit()
            new_limit = OtherLimitation(name_limitaion='workshop_limit', limitaion=json.dumps(dict_data))
            session.add(new_limit)
            await session.commit()
        await message.answer('ست شد')
        await gm_panel(message, state)
    except (IndexError, ValueError) as e:
        await message.answer('wrong form')
        await state.clear()
        await gm_panel(message, state)
