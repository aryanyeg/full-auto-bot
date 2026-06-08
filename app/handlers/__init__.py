from aiogram import Dispatcher
from .user_handlers.basics import router as basics_router
from .admin_handlers.admin_panel import router as admin_panel_router
from .game_handlers.game_panel import router as game_panel_router
from .game_handlers.buildings_creation import router as buildings_creation_router
from .game_handlers.media_panel import router as media_panel_router
from .game_handlers.robot_metada_panel import router as robot_metadata_panel_router
from .game_handlers.castle_part_handler import router as castle_part_router
from .user_handlers.user_game_handlers import router as user_game_router
from .game_handlers.port_workshop import router as port_workshop_router
from .user_handlers.war_panel_handler import router as war_panel_router
from .user_handlers.twitter import router as twitter_router
def register_handlers(dp: Dispatcher):
    dp.include_router(basics_router)
    dp.include_router(admin_panel_router)
    dp.include_router(game_panel_router)
    dp.include_router(buildings_creation_router)
    dp.include_router(media_panel_router)
    dp.include_router(robot_metadata_panel_router)
    dp.include_router(castle_part_router)
    dp.include_router(user_game_router)
    dp.include_router(port_workshop_router)
    dp.include_router(war_panel_router)
    dp.include_router(twitter_router)