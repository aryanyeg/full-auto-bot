from aiogram.fsm.state import State, StatesGroup

class PortWorkShopStates(StatesGroup):
    enter_port_panel = State()
    make_new_port_level = State()
    get_basic_info_boat = State()
    get_realm_boat = State()
    get_creation_cost_boat = State()
    choose_boat_to_remove = State()

    enter_work_shop = State()
    make_new_work_shop_level = State()
    get_basic_info_wartool = State()
    get_realm_wartool = State()
    get_creation_cost_wartool = State()
    choose_wartool_to_remove = State()
    enter_port_limit = State()
    enter_work_shop_limit = State()
class ControlRealmStates(StatesGroup):
    choose_action_for_realm = State()
    enter_info_for_new_realm = State()
    confirm_new_realm = State()
    choose_realm_for_delete = State()
    accept_or_reject_realm_realm_removal = State()


class AssetPanelStates(StatesGroup):
    choose_action_for_asset = State()
    enter_item_panel = State()
    add_new_item = State()
    enter_default_value_item = State()
    enter_is_exchangable_item = State()
    confirm_item_creation = State()
    ask_for_confirm_item_remove = State()
    choose_item_for_remove = State()

    enter_worker_panel = State()
    add_new_worker = State()
    enter_default_value_worker = State()
    enter_worker_consumes = State()
    enter_is_exchangable_worker = State()
    confirm_worker_creation = State()
    choose_worker_for_remove = State()
    ask_for_confirm_worker_remove = State()

    enter_soldier_panel = State()
    add_new_soldier = State()
    enter_soldier_datas = State()
    enter_soldier_consumes = State()
    enter_is_exchangable_soldier = State()
    confirm_soldier_creation = State()
    choose_soldier_for_delete = State()
    ask_for_confirm_soldier_delete = State()


class BuildingPanelStates(StatesGroup):
    enter_building_panel = State()
    make_new_building = State()
    enter_default_level_building = State()
    enter_realm_building = State()
    choose_building_for_realm = State()
    make_new_level_building = State()
    enter_building_creation_items = State()
    enter_building_update_items = State()
    enter_buildings_efficiencies = State()

    choose_building_for_delete = State()
    confirm_building_for_delete = State()


class CampPanelStates(StatesGroup):
    enter_camp_panel = State()
    make_new_camp = State()
    enter_default_level_camp = State()
    enter_realm_camp = State()
    enter_camp_soldier_efficiency = State()
    enter_amount_efficiency = State()
    enter_camp_creation_items = State()
    enter_camp_update_items = State()
    enter_camp_consumes_for_soldier_creation = State()

    choose_camp_for_delete = State()
    confirm_camp_removal = State()


class RealmsMediaStates(StatesGroup):
    choose_realm_for_alter = State()
    choose_field_of_media_change = State()
    get_media_for_field_of_change = State()


class RobotSettingsStates(StatesGroup):
    enter_robot_settings = State()
    enter_channel_id_for_campaign_channel = State()
    waiting_for_confirm_campaign_channel = State()
    waiting_for_wellcome_message = State()
    change_on_off = State()

class SendPhotoStates(StatesGroup):
    send_photo = State()


class CastlePanelStates(StatesGroup):
    enter_castle_panel = State()
    castle_creation_panel = State()
    get_castle_basic_info = State()
    get_castle_realm_state = State()
    waiting_for_castle_chat_id = State()
    ask_for_castle_creation_confirmation = State()
    choose_castle_for_delete = State()
    ask_confirm_castle_for_delete = State()
    make_new_castle_level = State()
    waiting_for_building_choose_set_limit = State()
    waiting_for_limit_message = State()
    choose_castle_to_change = State()
    choose_castle_field_of_alter = State()
    waiting_for_chat_id_alter = State()
    waiting_for_lord_alter = State()


class CastleUpStates(StatesGroup):
    choose_castle = State()
    choose_part_of_update = State()

    choose_castle_for_weekly_update = State()
    perform_weekly_update = State()