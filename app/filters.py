from aiogram import types
from aiogram.filters import BaseFilter
from aiogram.types import Message
from sqlalchemy import select
from app.bot_db.models import User, Settings
from cachetools import TTLCache


class IsBotActive(BaseFilter):
    def __init__(self, async_session_maker):
        self.async_session_maker = async_session_maker

    async def __call__(self, message: Message | types.CallbackQuery) -> bool:
        if isinstance(message, types.CallbackQuery):
            callback: types.CallbackQuery = message
            tel_id = callback.from_user.id
        else:
            tel_id = message.from_user.id
        async with self.async_session_maker() as session:
            res = await session.execute(select(Settings.is_active).limit(1))
            is_active = res.scalar_one_or_none()
        return is_active


is_active_cache = TTLCache(maxsize=500, ttl=3600)
admin_cache = TTLCache(maxsize=500, ttl=3600)
superuser_cache = TTLCache(maxsize=500, ttl=3600)


class IsActiveFilter(BaseFilter):
    def __init__(self, async_session_maker):
        self.async_session_maker = async_session_maker

    async def __call__(self, message: Message) -> bool:
        tel_id = message.from_user.id
        async with self.async_session_maker() as session:
            user = await session.execute(select(User).filter(User.telegram_id == tel_id))
            user = user.scalar_one_or_none()
            is_active = user is not None and user.is_active
        return is_active


class IsAdmin(BaseFilter):
    def __init__(self, async_session_maker):
        self.async_session_maker = async_session_maker

    async def __call__(self, message: Message | types.CallbackQuery) -> bool:
        if isinstance(message, types.CallbackQuery):
            callback: types.CallbackQuery = message
            tel_id = callback.from_user.id
        else:
            tel_id = message.from_user.id
        if tel_id in admin_cache:
            return admin_cache[tel_id]
        async with self.async_session_maker() as session:
            res = await session.execute(select(User).filter(User.telegram_id == tel_id))
            user = res.scalar_one_or_none()
            is_admin = user is not None and user.is_admin
            admin_cache[tel_id] = is_admin

        return is_admin


class IsBlocked(BaseFilter):
    def __init__(self, async_session_maker, invert=False):
        self.async_session_maker = async_session_maker
        self.invert = invert

    async def __call__(self, message: Message | types.CallbackQuery) -> bool:
        if isinstance(message, types.CallbackQuery):
            tel_id = message.from_user.id
        else:
            tel_id = message.from_user.id
        async with self.async_session_maker() as session:
            res = await session.execute(select(User).filter(User.telegram_id == tel_id))
            user = res.scalar_one_or_none()
            is_blocked = user is not None and user.is_blocked
        return not is_blocked if self.invert else is_blocked


class IsSuperUser(BaseFilter):
    def __init__(self, async_session_maker):
        self.async_session_maker = async_session_maker

    async def __call__(self, message: Message) -> bool:
        tel_id = message.from_user.id
        if tel_id in superuser_cache:
            return superuser_cache[tel_id]
        async with self.async_session_maker() as session:
            user = await session.execute(select(User).filter(User.telegram_id == tel_id))
            user = user.scalar_one_or_none()
            is_superuser = user is not None and user.is_superuser

            # Cache the result for 1 hour
            superuser_cache[tel_id] = is_superuser
        return is_superuser
