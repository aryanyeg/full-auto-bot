from aiogram.fsm.state import State, StatesGroup


class SetPanelStates(StatesGroup):
    waiting_for_owner_command = State()
    get_name_admin = State()
    get_id_admin = State()
    waiting_for_broadcast_message = State()
    waiting_for_telegram_id_blocking = State()
    make_superuser = State()
    get_name_superuser = State()
    get_id_superuser = State()