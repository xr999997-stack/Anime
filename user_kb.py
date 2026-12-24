import math
from typing import Any

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_kb(admin: bool = False) -> ReplyKeyboardMarkup:
    keyboard = [
        [
            KeyboardButton(text="🔎 Anime qidirish"),
            KeyboardButton(text="📚 Katalog"),
        ],
        [
            KeyboardButton(text="⭐ Sevimlilar"),
            KeyboardButton(text="▶️ Davom etish"),
        ],
    ]
    if admin:
        keyboard.append([KeyboardButton(text="⚙️ Admin panel")])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)


def anime_list_kb(
    items: list[dict[str, Any]],
    page: int,
    total: int,
    per_page: int,
    prefix: str,
    src: str,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for anime in items:
        builder.row(
            InlineKeyboardButton(
                text=f"🎬 {anime['title']}",
                callback_data=f"anm:{anime['id']}:{src}:{page}",
            )
        )

    total_pages = max(1, math.ceil(total / per_page))
    nav_row: list[InlineKeyboardButton] = []
    if page > 0:
        nav_row.append(
            InlineKeyboardButton(text="◀️ Oldingi", callback_data=f"{prefix}:{page - 1}")
        )
    if page + 1 < total_pages:
        nav_row.append(
            InlineKeyboardButton(text="Keyingi ▶️", callback_data=f"{prefix}:{page + 1}")
        )
    if nav_row:
        builder.row(*nav_row)

    builder.row(InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"))
    return builder.as_markup()


def progress_list_kb(
    items: list[dict[str, Any]],
    page: int,
    total: int,
    per_page: int,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for item in items:
        label = (
            f"▶️ {item['anime_title']} — "
            f"{item['season_number']}-fasl, {item['episode_number']}-qism"
        )
        builder.row(
            InlineKeyboardButton(
                text=label,
                callback_data=f"ep:{item['episode_id']}:0:r:{page}",
            )
        )

    total_pages = max(1, math.ceil(total / per_page))
    nav_row: list[InlineKeyboardButton] = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="◀️ Oldingi", callback_data=f"cont:{page - 1}"))
    if page + 1 < total_pages:
        nav_row.append(InlineKeyboardButton(text="Keyingi ▶️", callback_data=f"cont:{page + 1}"))
    if nav_row:
        builder.row(*nav_row)

    builder.row(InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"))
    return builder.as_markup()


def anime_detail_kb(
    anime_id: int,
    seasons: list[dict[str, Any]],
    is_fav: bool,
    src: str,
    src_page: int,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    season_buttons = [
        InlineKeyboardButton(
            text=(
                f"{s['season_number']}-fasl"
                + (f": {s['title']}" if s.get("title") else "")
            ),
            callback_data=f"ssn:{s['id']}:0:{src}:{src_page}",
        )
        for s in seasons
    ]
    for i in range(0, len(season_buttons), 2):
        builder.row(*season_buttons[i : i + 2])

    fav_text = "💔 Sevimlilardan o'chirish" if is_fav else "⭐ Sevimlilarga qo'shish"
    builder.row(
        InlineKeyboardButton(
            text=fav_text,
            callback_data=f"favt:{anime_id}:{src}:{src_page}",
        )
    )

    back_map = {
        "c": f"cat:{src_page}",
        "s": f"srch:{src_page}",
        "f": f"favs:{src_page}",
        "r": f"cont:{src_page}",
    }
    back_cb = back_map.get(src, "home")
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data=back_cb),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def episodes_grid_kb(
    anime_id: int,
    season_id: int,
    episodes: list[dict[str, Any]],
    ep_page: int,
    total: int,
    per_page: int,
    src: str,
    src_page: int,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    ep_buttons = [
        InlineKeyboardButton(
            text=f"{ep['episode_number']}-qism",
            callback_data=f"ep:{ep['id']}:{ep_page}:{src}:{src_page}",
        )
        for ep in episodes
    ]
    # 3 ustunli raqamli tugmalar ko'rinishi
    for i in range(0, len(ep_buttons), 3):
        builder.row(*ep_buttons[i : i + 3])

    total_pages = max(1, math.ceil(total / per_page))
    nav_row: list[InlineKeyboardButton] = []
    if ep_page > 0:
        nav_row.append(
            InlineKeyboardButton(
                text="◀️ Oldingi",
                callback_data=f"ssn:{season_id}:{ep_page - 1}:{src}:{src_page}",
            )
        )
    if ep_page + 1 < total_pages:
        nav_row.append(
            InlineKeyboardButton(
                text="Keyingi ▶️",
                callback_data=f"ssn:{season_id}:{ep_page + 1}:{src}:{src_page}",
            )
        )
    if nav_row:
        builder.row(*nav_row)

    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"anm:{anime_id}:{src}:{src_page}"),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def episode_detail_kb(
    episode: dict[str, Any],
    season_id: int,
    ep_page: int,
    src: str,
    src_page: int,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    watch_url = episode.get("watch_url")
    tg_file_id = episode.get("telegram_file_id")

    if watch_url:
        builder.row(InlineKeyboardButton(text="▶️ Tomosha qilish", url=watch_url))
        if tg_file_id:
            builder.row(
                InlineKeyboardButton(
                    text="📥 Videoni chatga yuborish",
                    callback_data=f"vid:{episode['id']}",
                )
            )
    elif tg_file_id:
        builder.row(
            InlineKeyboardButton(
                text="▶️ Tomosha qilish",
                callback_data=f"vid:{episode['id']}",
            )
        )

    back_cb = f"cont:{src_page}" if src == "r" else f"ssn:{season_id}:{ep_page}:{src}:{src_page}"
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data=back_cb),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def search_cancel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"))
    return builder.as_markup()