from html import escape
from urllib.parse import urlparse

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup


def h(text: str | int | None) -> str:
    return escape(str(text)) if text is not None else ""


def is_valid_url(url: str) -> bool:
    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


async def render_message(
    callback: CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    photo: str | None = None,
) -> None:
    """Matn va posterli (rasmli) sahifalar orasida xatosiz o‘tish yordamchisi."""
    msg = callback.message
    if msg is None:
        return

    has_photo = bool(msg.photo)

    if photo:
        try:
            await msg.delete()
        except TelegramBadRequest:
            pass
        await msg.answer_photo(photo=photo, caption=text, reply_markup=reply_markup)
        return

    if has_photo:
        try:
            await msg.delete()
        except TelegramBadRequest:
            pass
        await msg.answer(text=text, reply_markup=reply_markup)
        return

    try:
        await msg.edit_text(text=text, reply_markup=reply_markup)
    except TelegramBadRequest:
        await msg.answer(text=text, reply_markup=reply_markup)
