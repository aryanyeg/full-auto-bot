import logging
from sqlite3 import IntegrityError
from services.my_services import perform_building_cancellation, perform_camp_cancellation, relation_with_item_creation, \
    relation_with_item_and_worker_creation
from aiogram import types, Router
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot_db.models import Building, Item, BuildingCreationCost, BuildingUpdateCost, BuildingUpdateWorker, \
    BuildingCreationWorker, Worker, Realm, BuildingEfficiencies, BuildingEfficiencyWorkers, Soldier, Camp, \
    CampCreationCost, CampUpdateCost, CampConsumes
from .game_panel import asset_panel
from .states import AssetPanelStates, BuildingPanelStates, CampPanelStates

router = Router()


@router.message(lambda message: message.text == '|🏢|- مدیریت ساختمان های اقتصادی',
                AssetPanelStates.choose_action_for_asset)
async def economy_buildings_panel(message: types.Message, state: FSMContext):
    buttons = [
        [types.KeyboardButton(text='🏛 افزودن ساختمان')],
        [types.KeyboardButton(text='❌ حذف ساختمان')],
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer('📗 به بخش مدیریت ساختمان ها خوش امدید, لطفا از منوی زیر عملیات مدنظر خود را انتخاب کنید ',
                         reply_markup=reply_markup)
    await state.set_state(BuildingPanelStates.enter_building_panel)


@router.message(lambda message: message.text == '🔙', BuildingPanelStates.enter_building_panel)
async def back_from_building_panel(message: types.Message, state: FSMContext):
    await asset_panel(message, state)


@router.message(lambda message: message.text == '❌ حذف ساختمان', BuildingPanelStates.enter_building_panel)
async def remove_building(message: types.Message, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(Building))
    buildings = q.scalars().all()
    buttons = [
        [types.KeyboardButton(text=building.name)] for building in buildings
    ]
    buttons.append([types.KeyboardButton(text='🔙')])
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer("🕍  ساختمانی که قصد حذف ان را دارید را انتخاب کنید", reply_markup=reply_markup)
    await state.set_state(BuildingPanelStates.choose_building_for_delete)


@router.message(BuildingPanelStates.choose_building_for_delete)
async def get_building_to_delete(message: types.Message, state: FSMContext):
    if message.text == '🔙':
        await economy_buildings_panel(message, state)
        return
    building_name = message.text
    await state.update_data(building_name=building_name)
    buttons = [
        [types.KeyboardButton(text='✅')],
        [types.KeyboardButton(text='❌')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.reply(f'📗  {message.text} ایا از حذف  اطمینان دارید؟', reply_markup=reply_markup)
    await state.set_state(BuildingPanelStates.confirm_building_for_delete)


@router.message(BuildingPanelStates.confirm_building_for_delete)
async def confirm_building_removal(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '❌':
        await economy_buildings_panel(message, state)
        return
    data = await state.get_data()
    building_name = data['building_name']
    q = await session.execute(select(Building).filter(Building.name == building_name))
    building = q.scalar_one_or_none()
    await session.delete(building)
    await session.commit()
    await message.reply('ساختمان مدنظر با موفقیت حذف شد')
    await economy_buildings_panel(message, state)


@router.message(lambda message: message.text == '🏛 افزودن ساختمان', BuildingPanelStates.enter_building_panel)
async def start_building_creation(message: types.Message, state: FSMContext):
    form = """
    نام انگلیسی ساختمان: "x"
    نام نمایشی ساختمان: "معدن"
    ایموجی: "⛄️"
    """
    await message.reply(
        'از فرم زیر برای وارد کردن اطلاعات اولیه ساختمان استفاده کنید 📌,  توجه داشته باشید که هیچ تغییری در فرم ایجاد نشود و اطلاعات درون "" ها وارد شود.')
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer(form, reply_markup=reply_markup)
    await state.set_state(BuildingPanelStates.make_new_building)


@router.message(BuildingPanelStates.make_new_building)
async def make_new_building(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await economy_buildings_panel(message, state)
        return
    form = message.text
    l_form = form.split('\n')
    try:
        name = l_form[0].split('"')[1]
        verbose_name = l_form[1].split('"')[1]
        emoji = l_form[2].split('"')[1]
        await message.reply(f"""اطلاعات ساختمان شما 🍂: 
        {name}, {verbose_name}, {emoji}""")
        await state.update_data(name=name, verbose_name=verbose_name, emoji=emoji)
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.reply('📌 لول اولیه ساختمان را در دارایی کاربر وارد کنید', reply_markup=reply_markup)
        await state.set_state(BuildingPanelStates.enter_default_level_building)
    except (IndexError, KeyError):
        await message.answer('❌ فرم وارد شده صحیح نمیباشد لطفا دوباره امتحان کنید.')
        await economy_buildings_panel(message, state)


@router.message(BuildingPanelStates.enter_default_level_building)
async def check_level_go_for_realm(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await economy_buildings_panel(message, state)
        return
    try:
        default_level = int(message.text)
        await state.update_data(default_level=default_level)
        q = await session.execute(select(Realm))
        realms = q.scalars().all()
        buttons = [
            [types.KeyboardButton(text=realm.name)] for realm in realms
        ]
        buttons.append([types.KeyboardButton(text='general')])
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.reply('📌 این ساختمان مخصوص کدام قاره باشد؟', reply_markup=reply_markup)
        await state.set_state(BuildingPanelStates.enter_realm_building)
    except ValueError:
        await message.reply('❌ برای لول اولیه یک عدد کامل وارد کنید')
        await economy_buildings_panel(message, state)


@router.message(BuildingPanelStates.enter_realm_building)
async def check_realm_go_for_creation_source(message: types.Message, state: FSMContext, session: AsyncSession):
    realm_text = message.text
    if realm_text == 'general':
        realm = 'general'
    else:
        try:
            q = await session.execute(select(Realm).filter(Realm.name == realm_text))
            realm_m = q.scalar_one()
            realm = realm_m.name
        except NoResultFound:
            await message.reply('❌ اقلیم وارد شده معتبر نمیباشد')
            await economy_buildings_panel(message, state)
            return
    data = await state.get_data()
    name = data['name']
    verbose_name = data['verbose_name']
    emoji = data['emoji']
    default_level = data['default_level']
    new_building = Building(name=name, verbose_name=verbose_name, emoji=emoji, default_level=default_level, realm=realm)
    session.add(new_building)
    await session.commit()
    await state.update_data(new_building_id=new_building.id)
    q = await session.execute(select(Item))
    items = q.scalars().all()
    l_items = [f'{item.emoji} {item.name} : 0' for item in items]
    q_workers = await session.execute(select(Worker))
    workers = q_workers.scalars().all()
    l_workers = [f'{worker.emoji} {worker.name} : 0' for worker in workers]
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    formatted_items = '\n'.join(l_items) + '\n' + '\n'.join(l_workers)
    await state.update_data(formatted_items=formatted_items)
    await message.answer(f"""🏦 هزینه ساخت ساختمان را وارد کنید

    چه میزان از هر ایتم برای ساخت این ساختمان مورد نیاز است؟(اگر ایتمی ازین لیست در ساخت مشارکت ندارد ان را حذف کنید)

    {formatted_items}
    """, reply_markup=reply_markup)
    await state.set_state(BuildingPanelStates.enter_building_creation_items)


@router.message(BuildingPanelStates.enter_building_creation_items)
async def check_building_creation_items(message: types.Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    building_id = data['new_building_id']
    if message.text == '🔙':
        await perform_building_cancellation(session,message,state,building_id,func=economy_buildings_panel)
        return
    form = message.text
    l_form = form.split('\n')
    building_create_item_dict, building_create_worker_dict = await relation_with_item_and_worker_creation(l_form,
                                                                                                          session,
                                                                                                          message,
                                                                                                          state,
                                                                                                          building_id,
                                                                                                          func=economy_buildings_panel)
    if building_create_item_dict == 'False':
        return
    if building_create_item_dict:
        for item_id in building_create_item_dict.keys():
            try:
                building_creation_price = BuildingCreationCost(building_id=building_id, item_id=item_id,
                                                               amount=building_create_item_dict[item_id])
                session.add(building_creation_price)
                await session.commit()
            except IntegrityError:
                text = '❌ شما از یک ایتم بیشتر از یکبار در فرم استفاده کردید'
                await perform_building_cancellation(session=session, message=message, state=state, text=text,
                                                    building_id=building_id, func=economy_buildings_panel)
                return
    if building_create_worker_dict:
        for worker_id in building_create_worker_dict.keys():
            try:
                building_creation_worker = BuildingCreationWorker(building_id=building_id, worker_id=worker_id,
                                                                  amount=building_create_worker_dict[worker_id])
                session.add(building_creation_worker)
                await session.commit()
            except IntegrityError:
                text = '❌ شما از یک کارگر بیشتر از یکبار در فرم استفاده کردید'
                await perform_building_cancellation(session=session, message=message, state=state, text=text,
                                                    building_id=building_id, func=economy_buildings_panel)
                return
    formatted_items = data['formatted_items']
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer(f"""🏦 هزینه ارتقای ساختمان را وارد کنید

    چه میزان از هر ایتم برای ارتقای این ساختمان مورد نیاز است؟(اگر ایتمی ازین لیست در ساخت مشارکت ندارد ان را حذف کنید)

    {formatted_items}
    """, reply_markup=reply_markup)
    await state.set_state(BuildingPanelStates.enter_building_update_items)


@router.message(BuildingPanelStates.enter_building_update_items)
async def check_building_update_items(message: types.Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    building_id = data['new_building_id']
    if message.text == '🔙':
        await perform_building_cancellation(session,message,state,building_id,func=economy_buildings_panel)
        return
    form = message.text
    l_form = form.split('\n')
    building_update_item_dict, building_update_worker_dict = await relation_with_item_and_worker_creation(l_form,
                                                                                                          session,
                                                                                                          message,
                                                                                                          state,
                                                                                                          building_id,
                                                                                                          func=economy_buildings_panel)
    if building_update_item_dict == 'False':
        return
    if building_update_item_dict:
        for item_id in building_update_item_dict.keys():
            try:
                building_creation_price = BuildingUpdateCost(building_id=building_id, item_id=item_id,
                                                             amount=building_update_item_dict[item_id])
                session.add(building_creation_price)
                await session.commit()
            except IntegrityError:
                text = '❌ شما از یک ایتم بیشتر از یکبار در فرم استفاده کردید'
                await perform_building_cancellation(session=session, message=message, state=state, text=text,
                                                    building_id=building_id, func=economy_buildings_panel)
                return
    if building_update_worker_dict:
        for worker_id in building_update_worker_dict.keys():
            try:
                building_creation_worker = BuildingUpdateWorker(building_id=building_id, worker_id=worker_id,
                                                                amount=building_update_worker_dict[worker_id])
                session.add(building_creation_worker)
                await session.commit()
            except IntegrityError:
                text = '❌ شما از یک کارگر بیشتر از یکبار در فرم استفاده کردید'
                await perform_building_cancellation(session=session, message=message, state=state, text=text,
                                                    building_id=building_id, func=economy_buildings_panel)
                return
    formatted_items = data['formatted_items']
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.reply('🐉 برای اخرین مرحله بازدهی این ساختمان به ازای هر لول چه چیز هایی خواهد بود؟',
                        reply_markup=reply_markup)
    await message.answer(f'{formatted_items}')
    await state.set_state(BuildingPanelStates.enter_buildings_efficiencies)


@router.message(BuildingPanelStates.enter_buildings_efficiencies)
async def check_building_efficiencies(message: types.Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    building_id = data['new_building_id']
    if message.text == '🔙':
        await perform_building_cancellation(session, message, state, building_id, economy_buildings_panel)
        return
    form = message.text
    l_form = form.split('\n')
    efficiency_item_dict, efficiency_worker_dict = await relation_with_item_and_worker_creation(l_form,
                                                                                                session, message, state,
                                                                                                building_id,
                                                                                                func=economy_buildings_panel)
    if efficiency_item_dict == 'False':
        return
    if efficiency_item_dict:
        for item_id in efficiency_item_dict.keys():
            try:
                building_efficiency = BuildingEfficiencies(building_id=building_id, item_id=item_id,
                                                           amount=efficiency_item_dict[item_id])
                session.add(building_efficiency)
                await session.commit()
            except IntegrityError:
                text = '❌ برای بازدهی ایتم تکراری وارد نکنید'
                await perform_building_cancellation(session=session, message=message, state=state, text=text,
                                                    building_id=building_id, func=economy_buildings_panel)
                return
    if efficiency_worker_dict:
        for worker_id in efficiency_worker_dict.keys():
            try:
                building_worker_efficiency = BuildingEfficiencyWorkers(building_id=building_id, worker_id=worker_id,
                                                                       amount=efficiency_worker_dict[worker_id])
                session.add(building_worker_efficiency)
            except IntegrityError:
                await perform_building_cancellation(session=session, message=message, state=state,
                                                    text='dont enter a worker twice', building_id=building_id,
                                                    func=economy_buildings_panel)
                return
    await session.commit()
    await message.reply('ساخته شد')
    await economy_buildings_panel(message, state)


# camps panel
@router.message(lambda message: message.text == '|🏕|- مدیریت کمپ ها نظامی', AssetPanelStates.choose_action_for_asset)
async def camp_panel(message: types.Message, state: FSMContext):
    await state.clear()
    buttons = [
        [types.KeyboardButton(text='🎠 ساخت کمپ جدید')],
        [types.KeyboardButton(text='❌ حذف کمپ')],
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.reply('🏕 به بخش مدیریت کمپ ها خوش امدید, از منوی زیر بخش مدنظر خود را انتخاب کنید',
                        reply_markup=reply_markup)
    await state.set_state(CampPanelStates.enter_camp_panel)


@router.message(lambda message: message.text == '🎠 ساخت کمپ جدید', CampPanelStates.enter_camp_panel)
async def start_camp_creation(message: types.Message, state: FSMContext):
    await message.reply("""
    لطفا از فرم زیر برای وارد کردن اطلاعات اولیه کمپ جدید استفاهد کنید 📌
    """)
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer("""
    🎭 emoji : 👷
    ⛺️ نام انگلیسی: swordman camp
    📬 نام فارسی و نمایشی : کمپ شمشیرزن
    """, reply_markup=reply_markup)
    await state.set_state(CampPanelStates.make_new_camp)


@router.message(CampPanelStates.make_new_camp)
async def get_new_camp_basic_infos(message: types.Message, state: FSMContext):
    if message.text == '🔙':
        await camp_panel(message, state)
        return
    form = message.text
    try:
        l_form = form.split('\n')
        emoji = l_form[0].split(':')[1].strip()
        name = l_form[1].split(':')[1].strip()
        verbose_name = l_form[2].split(':')[1].strip()
        await state.update_data(emoji=emoji, name=name, verbose_name=verbose_name)
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.reply(f"""اطلاعات ساختمان شما 🍂: 
                {name}, {verbose_name}, {emoji}""")
        await message.answer('📌  لول اولیه این کمپ در دارایی کاربر چند است؟', reply_markup=reply_markup)
        await state.set_state(CampPanelStates.enter_default_level_camp)
    except (IndexError, KeyError):
        await message.reply('❌ فرم به شکل صحیح ساخته نشده است')
        await camp_panel(message, state)
        return


@router.message(CampPanelStates.enter_default_level_camp)
async def get_default_level_camp(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await camp_panel(message, state)
        return
    try:
        default_level = int(message.text)
        await state.update_data(default_level=default_level)
        q = await session.execute(select(Realm))
        realms = q.scalars().all()
        buttons = [
            [types.KeyboardButton(text=f'{realm.name}')] for realm in realms
        ]
        buttons.append([types.KeyboardButton(text='general')])
        buttons.append([types.KeyboardButton(text='🔙')])

        await message.reply('📌 این کمپ مخصوص کدام اقلیم میباشد؟',
                            reply_markup=types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True,
                                                                   selective=True))
        await state.set_state(CampPanelStates.enter_realm_camp)
    except ValueError as e:
        logging.error(str(e))
        await message.reply('❌ لول اولیه باید یک عدد کامل باشد')
        await camp_panel(message, state)
        return


@router.message(CampPanelStates.enter_realm_camp)
async def get_realm_camp(message: types.Message, state: FSMContext, session: AsyncSession):
    if message.text == '🔙':
        await camp_panel(message, state)
        return
    realm = message.text
    await state.update_data(realm=realm)
    q = await session.execute(select(Soldier))
    soldiers = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=f'{soldier.emoji} {soldier.name}', callback_data=str(soldier.id))] for soldier
        in soldiers
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='back_no_campp')])
    reply_markup = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.reply('📌 این کمپ چه سربازی را بازدهی میدهد؟', reply_markup=reply_markup)
    await state.set_state(CampPanelStates.enter_camp_soldier_efficiency)


@router.callback_query(CampPanelStates.enter_camp_soldier_efficiency)
async def get_camp_soldier_efficiency(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == 'back_no_campp':
        await callback.message.edit_text('❌ ساخت سرباز لغو شد')
        await camp_panel(callback.message, state)
        return
    soldier_id = int(callback.data)
    await state.update_data(soldier_id=soldier_id)
    await callback.message.answer('📌 بازدهی این سرباز به ازای هر لول کمپ چقدر است؟')
    await state.set_state(CampPanelStates.enter_amount_efficiency)


@router.message(CampPanelStates.enter_amount_efficiency)
async def get_amount_efficiency_and_semi_create_camp(message: types.Message, state: FSMContext, session: AsyncSession):
    try:
        efficiency_amount = int(message.text)
        data = await state.get_data()
        emoji = data['emoji']
        name = data['name']
        verbose_name = data['verbose_name']
        default_level = data['default_level']
        realm = data['realm']
        soldier_id = data['soldier_id']
        try:
            new_camp = Camp(name=name, verbose_name=verbose_name, emoji=emoji, default_level=default_level, realm=realm,
                            efficiency_soldier_id=soldier_id, efficiency_amount=efficiency_amount)
            session.add(new_camp)
            await session.commit()
        except IntegrityError as e:
            await message.answer('کمپ با نام تکراری نمیشود')
            await asset_panel(message, state)
            return
        await state.update_data(camp_id=new_camp.id)
        q = await session.execute(select(Item))
        items = q.scalars().all()
        l_items = [f'{item.emoji} {item.name} : 0' for item in items]
        formatted_items = '\n'.join(l_items)
        await state.update_data(formatted_items=formatted_items)
        buttons = [
            [types.KeyboardButton(text='🔙')]
        ]
        reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
        await message.reply("""
        📌 هزینه ساخت این کمپ چه خواهد بود؟
        از فرم زیر برای ارسال هزینه ساخت استفاده کتید.
        """, reply_markup=reply_markup)
        await message.answer(formatted_items)
        await state.set_state(CampPanelStates.enter_camp_creation_items)
    except ValueError:
        await message.reply('❌ مقدار بازدهی باید عددی کامل باشد')
        await camp_panel(message, state)
    except IntegrityError:
        await message.reply('اقلیمی با همین نام از قبل وجود دارد')
        await camp_panel(message, state)


@router.message(CampPanelStates.enter_camp_creation_items)
async def get_camp_creation_items(message: types.Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    camp_id = data['camp_id']
    if message.text == '🔙':
        await perform_camp_cancellation(session, message, state, camp_id, camp_panel)
        return
    form = message.text
    l_form = form.split('\n')
    camp_create_item_dict = await relation_with_item_creation(l_form, session, message, state, camp_id, camp_panel)
    if camp_create_item_dict == 'False':
        return
    if camp_create_item_dict:
        for item_id in camp_create_item_dict.keys():
            try:
                camp_creation_cost = CampCreationCost(camp_id=camp_id, item_id=item_id,
                                                      amount=camp_create_item_dict[item_id])
                session.add(camp_creation_cost)
                await session.commit()
            except IntegrityError:
                text = '❌ از هر ایتم نهایت میتوانید یکبار در هزینه کمپ استفاده کنید'
                await perform_camp_cancellation(session, message, state, camp_id, camp_panel, text)
                return

    formatted_items = data['formatted_items']
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer(f"""🏦 هزینه ارتقای کمپ را وارد کنید

      چه میزان از هر ایتم برای ارتقای این کمپ مورد نیاز است؟(اگر ایتمی ازین لیست در ساخت مشارکت ندارد ان را حذف کنید)
""")
    await message.answer(formatted_items, reply_markup=reply_markup)
    await state.set_state(CampPanelStates.enter_camp_update_items)


@router.message(CampPanelStates.enter_camp_update_items)
async def get_camp_updates(message: types.Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    camp_id = data['camp_id']
    if message.text == '🔙':
        await perform_camp_cancellation(session, message, state, camp_id, camp_panel)
        return
    form = message.text
    l_form = form.split('\n')
    camp_update_item_dict = await relation_with_item_creation(l_form, session, message, state, camp_id, camp_panel)
    if camp_update_item_dict == 'False':
        return
    if camp_update_item_dict:
        for item_id in camp_update_item_dict.keys():
            try:
                camp_update_cost = CampUpdateCost(camp_id=camp_id, item_id=item_id,
                                                  amount=camp_update_item_dict[item_id])
                session.add(camp_update_cost)
                await session.commit()
            except IntegrityError:
                text = '❌ از هر ایتم نهایت میتوانید یکبار در هزینه کمپ استفاده کنید'
                await perform_camp_cancellation(session, message, state, camp_id, camp_panel, text)
                return

    formatted_items = data['formatted_items']
    buttons = [
        [types.KeyboardButton(text='🔙')]
    ]
    reply_markup = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, selective=True)
    await message.answer(f"""📌 کمپ به هنگام ساخت سرباز قرار داده شده برای خود میتواند به ازای هر سرباز ایتمی را مصرف کند( مثال برای ساخت هر سوارکار یک رعیت و یک اسب مصرف میکند) 
اگر قصد این را دارید که چنین ویژگی برای کمپ وجود داشته باشد از فرم زیر استفاده کنید در غیر این صورت ان را بدون هیچ تغییری ارسال کنید.""")
    await message.answer(formatted_items, reply_markup=reply_markup)
    await state.set_state(CampPanelStates.enter_camp_consumes_for_soldier_creation)


@router.message(CampPanelStates.enter_camp_consumes_for_soldier_creation)
async def get_camp_consumes_for_soldier_creation(message: types.Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    camp_id = data['camp_id']
    if message.text == '🔙':
        await perform_camp_cancellation(session, message, state, camp_id, camp_panel)
        return
    form = message.text
    l_form = form.split('\n')
    camp_consumes_for_each_dict = await relation_with_item_creation(l_form, session, message, state, camp_id,
                                                                    camp_panel)
    if camp_consumes_for_each_dict == 'False':
        return
    if camp_consumes_for_each_dict:
        for item_id in camp_consumes_for_each_dict.keys():
            try:
                camp_consume_per_soldier = CampConsumes(camp_id=camp_id, item_id=item_id,
                                                        amount=camp_consumes_for_each_dict[item_id])
                session.add(camp_consume_per_soldier)
                await session.commit()
            except IntegrityError:
                text = '❌ از هر ایتم نهایت میتوانید یکبار در هزینه کمپ استفاده کنید'
                await perform_camp_cancellation(session, message, state, camp_id, camp_panel, text)
                return
    await message.answer('✅ کمپ مدنظر شما با موفقیت ساخته شد.')
    await camp_panel(message, state)


@router.message(lambda message: message.text == '❌ حذف کمپ', CampPanelStates.enter_camp_panel)
async def select_camp_for_remove(message: types.Message, state: FSMContext, session: AsyncSession):
    q = await session.execute(select(Camp))
    camps = q.scalars().all()
    buttons = [
        [types.InlineKeyboardButton(text=f'{camp.emoji} {camp.name}', callback_data=f'{camp.id}:{camp.name}')] for camp
        in camps
    ]
    buttons.append([types.InlineKeyboardButton(text='🔙', callback_data='backkkk_dont_remove')])
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons, rows=2)
    await message.answer('⚒️ قصد حذف کدام یک از ایتم هارا دارید؟', reply_markup=keyboard)
    await state.set_state(CampPanelStates.choose_camp_for_delete)


@router.callback_query(CampPanelStates.choose_camp_for_delete)
async def ask_for_confirm_camp_removal(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'backkkk_dont_remove':
        await callback.message.delete()
        await camp_panel(callback.message, state)
        return
    camp_id, camp_name = callback.data.split(':')
    await state.update_data(camp_id=camp_id)
    buttons = [
        [types.InlineKeyboardButton(text='✅', callback_data='confirm_camp_removal')],
        [types.InlineKeyboardButton(text='❌', callback_data='cancel_camp_removal')],
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons, rows=2)
    await callback.message.edit_text(f'⁉️ ایا حذف {camp_name} را تایید میکنید؟', reply_markup=keyboard)
    await state.set_state(CampPanelStates.confirm_camp_removal)


@router.callback_query(CampPanelStates.confirm_camp_removal)
async def perform_camp_removal(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    if callback.data == 'cancel_camp_removal':
        await callback.message.delete()
        await camp_panel(callback.message, state)
        return
    data = await state.get_data()
    camp_id = data['camp_id']
    q = await session.execute(select(Camp).filter(Camp.id == camp_id))
    camp = q.scalar_one_or_none()
    await session.delete(camp)
    await session.commit()
    await callback.message.edit_text('کمپ مدنظر با موفقیت حذف شد')
    await camp_panel(callback.message, state)
