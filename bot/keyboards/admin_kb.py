import math
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_main_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="➕ Qo'shish", callback_data="adm:add"),
        InlineKeyboardButton(text="✏️ Tahrirlash", callback_data="adm:edit"),
    )
    builder.row(
        InlineKeyboardButton(text="🗑 O'chirish", callback_data="adm:del"),
    )
    builder.row(
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def admin_entity_menu_kb(action: str) -> InlineKeyboardMarkup:
    labels = {
        "add": ("🎬 Anime qo'shish", "📂 Fasl qo'shish", "🎞 Qism qo'shish"),
        "edit": ("🎬 Animeni tahrirlash", "📂 Faslni tahrirlash", "🎞 Qismni tahrirlash"),
        "del": ("🎬 Animeni o'chirish", "📂 Faslni o'chirish", "🎞 Qismni o'chirish"),
    }
    a_lbl, s_lbl, e_lbl = labels[action]
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=a_lbl, callback_data=f"adm:{action}:anm"))
    builder.row(InlineKeyboardButton(text=s_lbl, callback_data=f"adm:{action}:ssn"))
    builder.row(InlineKeyboardButton(text=e_lbl, callback_data=f"adm:{action}:ep"))
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="adm:menu"),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def admin_select_anime_kb(
    items: list[dict[str, Any]],
    action: str,
    page: int,
    total: int,
    per_page: int,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for anime in items:
        builder.row(
            InlineKeyboardButton(
                text=f"🎬 {anime['title']}",
                callback_data=f"adm:pa:{action}:{anime['id']}",
            )
        )

    total_pages = max(1, math.ceil(total / per_page))
    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(
            InlineKeyboardButton(text="◀️ Oldingi", callback_data=f"adm:sa:{action}:{page - 1}")
        )
    if page + 1 < total_pages:
        nav.append(
            InlineKeyboardButton(text="Keyingi ▶️", callback_data=f"adm:sa:{action}:{page + 1}")
        )
    if nav:
        builder.row(*nav)

    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="adm:menu"),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def admin_select_season_kb(
    seasons: list[dict[str, Any]],
    action: str,
    back_action: str,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for s in seasons:
        title = f"{s['season_number']}-fasl" + (f": {s['title']}" if s.get("title") else "")
        builder.row(
            InlineKeyboardButton(text=title, callback_data=f"adm:ps:{action}:{s['id']}")
        )
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"adm:sa:{back_action}:0"),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def admin_select_episode_kb(
    episodes: list[dict[str, Any]],
    action: str,
    season_id: int,
    anime_id: int,
    page: int,
    total: int,
    per_page: int,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    ep_btns = [
        InlineKeyboardButton(
            text=f"{ep['episode_number']}-qism",
            callback_data=f"adm:pe:{action}:{ep['id']}",
        )
        for ep in episodes
    ]
    for i in range(0, len(ep_btns), 3):
        builder.row(*ep_btns[i : i + 3])

    total_pages = max(1, math.ceil(total / per_page))
    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(
            InlineKeyboardButton(
                text="◀️ Oldingi",
                callback_data=f"adm:se:{action}:{season_id}:{page - 1}",
            )
        )
    if page + 1 < total_pages:
        nav.append(
            InlineKeyboardButton(
                text="Keyingi ▶️",
                callback_data=f"adm:se:{action}:{season_id}:{page + 1}",
            )
        )
    if nav:
        builder.row(*nav)

    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"adm:pa:{action}:{anime_id}"),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def admin_edit_anime_fields_kb(anime_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Nom", callback_data=f"adm:efa:{anime_id}:title"),
        InlineKeyboardButton(text="Muqobil nom", callback_data=f"adm:efa:{anime_id}:alt_title"),
    )
    builder.row(
        InlineKeyboardButton(text="Janr", callback_data=f"adm:efa:{anime_id}:genre"),
        InlineKeyboardButton(text="Yil", callback_data=f"adm:efa:{anime_id}:year"),
    )
    builder.row(
        InlineKeyboardButton(text="Tavsif", callback_data=f"adm:efa:{anime_id}:description"),
        InlineKeyboardButton(text="Poster", callback_data=f"adm:efa:{anime_id}:poster_file_id"),
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="adm:sa:ea:0"),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def admin_edit_season_fields_kb(season_id: int, anime_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Fasl raqami", callback_data=f"adm:efs:{season_id}:season_number"),
        InlineKeyboardButton(text="Fasl nomi", callback_data=f"adm:efs:{season_id}:title"),
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"adm:pa:es:{anime_id}"),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def admin_edit_episode_fields_kb(episode_id: int, season_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Qism raqami", callback_data=f"adm:efe:{episode_id}:episode_number"),
        InlineKeyboardButton(text="Qism nomi", callback_data=f"adm:efe:{episode_id}:title"),
    )
    builder.row(
        InlineKeyboardButton(text="Rasmiy havola", callback_data=f"adm:efe:{episode_id}:watch_url"),
        InlineKeyboardButton(text="Telegram video", callback_data=f"adm:efe:{episode_id}:telegram_file_id"),
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"adm:se:ee:{season_id}:0"),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home"),
    )
    return builder.as_markup()


def admin_confirm_delete_kb(entity: str, entity_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"adm:cdel:{entity}:{entity_id}"),
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:cancel"),
    )
    return builder.as_markup()


def admin_skip_cancel_kb(allow_skip: bool = True) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if allow_skip:
        builder.row(InlineKeyboardButton(text="⏭ O'tkazib yuborish", callback_data="adm:skip"))
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:cancel"))
    return builder.as_markup()
