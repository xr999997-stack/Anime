from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message

from bot.config import config


def is_admin(user_id: int | None) -> bool:
    return user_id is not None and user_id in config.admin_ids


class AdminFilter(BaseFilter):
    async def __call__(self, event: Message | CallbackQuery) -> bool:
        user = event.from_user
        return is_admin(user.id if user else None)
