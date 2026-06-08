from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State


class UserStates(StatesGroup):
    get_channel_username = State()

class PlayerPanelStates(StatesGroup):
    choose_main_field = State()
    enter_economy_panel = State()
    enter_war_panel = State()
    enter_twitter_panel = State()

    enter_lord_name = State()
    wait_for_confirm_lord_name = State()

    choose_realm_trade =State()
    choose_castle_trade =State()
    choose_item_to_send = State()
    choose_amount_to_send = State()
    choose_item_to_receive = State()
    choose_amount_to_receive = State()

    choose_building_to_up = State()
    send_amount_level_to_up = State()

    castle_up_level = State()

    enter_work_shop = State()
    update_work_shop = State()
    choose_wartool_to_build = State()
    send_amount_wartool_to_build = State()

    enter_port = State()
    update_port = State()
    choose_ship_to_build = State()
    send_amount_ship_to_build = State()

    choose_realm_from_campaign = State()
    choose_castle_from_campaign = State()
    choose_realm_to_campaign = State()
    choose_castle_to_campaign = State()
    ask_for_army = State()
    check_boats = State()
    ask_for_time = State()
    ask_for_confirm_move = State()
    do_move = State()
    choose_realm_siege = State()
    choose_castle_siege = State()
    ask_army_siege = State()
    confirm_siege = State()
    choose_kind_attack = State()
    choose_realm_attack = State()
    choose_castle_attack = State()
    ask_army_attack = State()
    confirm_attack = State()


from aiogram.fsm.state import State,StatesGroup

class TwitterStates(StatesGroup):
    send_title_state = State()
    send_twitt_state = State()
    confirm_twitt_state = State()

