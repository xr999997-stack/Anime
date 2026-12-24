from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database import Database
from bot.filters import is_admin
from bot.keyboards.user_kb import (
    anime_detail_kb,
    anime_list_kb,
    episode_detail_kb,
    episodes_grid_kb,
    main_menu_kb,
    progress_list_kb,
    search_cancel_kb,
)
from bot.states import SearchState
from bot.utils import h, render_message

user_router = Router(name="user")

CATALOG_PER_PAGE = 8
EPISODES_PER_PAGE = 12


@user_router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    admin = is_admin(message.from_user.id if message.from_user else None)
    await message.answer(
        "👋 <b>Anime botga xush kelibsiz!</b>\n\n"
        "Quyidagi menyu tugmalari orqali anime qidirishingiz, katalogni ko‘rishingiz, "
        "sevimlilarni saqlashingiz va oxirgi tanlagan qismingizdan davom etishingiz mumkin.",
        reply_markup=main_menu_kb(admin=admin),
    )


@user_router.callback_query(F.data == "home")
async def cb_home(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    admin = is_admin(callback.from_user.id)
    if callback.message:
        try:
            await callback.message.delete()
        except Exception:
            pass
        await callback.message.answer(
            "🏠 <b>Bosh menyu</b>\nKerakli bo‘limni tanlang:",
            reply_markup=main_menu_kb(admin=admin),
        )
    await callback.answer()


# -------------------- KATALOG --------------------


@user_router.message(F.text == "📚 Katalog")
async def msg_catalog(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    items, total = await db.list_anime(page=0, per_page=CATALOG_PER_PAGE)
    if not items:
        await message.answer("📚 Katalog hozircha bo‘sh. Tez orada animelar qo‘shiladi.")
        return
    await message.answer(
        f"📚 <b>Anime katalogi</b> (jami: {total} ta)\nKerakli animeni tanlang:",
        reply_markup=anime_list_kb(items, 0, total, CATALOG_PER_PAGE, prefix="cat", src="c"),
    )


@user_router.callback_query(F.data.startswith("cat:"))
async def cb_catalog(callback: CallbackQuery, db: Database) -> None:
    page = int(callback.data.split(":")[1])
    items, total = await db.list_anime(page=page, per_page=CATALOG_PER_PAGE)
    if not items:
        await render_message(callback, "📚 Katalog hozircha bo‘sh.")
        await callback.answer()
        return
    await render_message(
        callback,
        f"📚 <b>Anime katalogi</b> (jami: {total} ta)\nKerakli animeni tanlang:",
        reply_markup=anime_list_kb(items, page, total, CATALOG_PER_PAGE, prefix="cat", src="c"),
    )
    await callback.answer()


# -------------------- QIDIRUV --------------------


@user_router.message(F.text == "🔎 Anime qidirish")
async def msg_search_start(message: Message, state: FSMContext) -> None:
    await state.set_state(SearchState.waiting_for_query)
    await message.answer(
        "🔎 <b>Anime qidirish</b>\n\nAnime nomini yoki muqobil nomini yozing:",
        reply_markup=search_cancel_kb(),
    )


@user_router.message(SearchState.waiting_for_query, F.text)
async def msg_search_query(message: Message, state: FSMContext, db: Database) -> None:
    query = message.text.strip()
    if query in {"📚 Katalog", "⭐ Sevimlilar", "▶️ Davom etish", "⚙️ Admin panel"}:
        await state.clear()
        return

    items, total = await db.search_anime(query=query, page=0, per_page=CATALOG_PER_PAGE)
    if not items:
        await message.answer(
            f"😕 <b>«{h(query)}»</b> bo‘yicha hech narsa topilmadi.\n\n"
            "Nomni boshqacha yozib ko‘ring (masalan, qisqaroq yoki inglizcha/muqobil nomini yozing):",
            reply_markup=search_cancel_kb(),
        )
        return

    await state.update_data(search_query=query)
    await state.set_state(None)
    await message.answer(
        f"🔎 <b>«{h(query)}»</b> bo‘yicha natijalar ({total} ta):",
        reply_markup=anime_list_kb(items, 0, total, CATALOG_PER_PAGE, prefix="srch", src="s"),
    )


@user_router.callback_query(F.data.startswith("srch:"))
async def cb_search_page(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    page = int(callback.data.split(":")[1])
    data = await state.get_data()
    query = data.get("search_query", "")
    if not query:
        await state.set_state(SearchState.waiting_for_query)
        await render_message(
            callback,
            "🔎 Qidiruv uchun anime nomini yozing:",
            reply_markup=search_cancel_kb(),
        )
        await callback.answer()
        return

    items, total = await db.search_anime(query=query, page=page, per_page=CATALOG_PER_PAGE)
    if not items:
        await render_message(
            callback,
            f"😕 <b>«{h(query)}»</b> bo‘yicha natija topilmadi. Nomni boshqacha yozib ko‘ring.",
            reply_markup=search_cancel_kb(),
        )
        await callback.answer()
        return

    await render_message(
        callback,
        f"🔎 <b>«{h(query)}»</b> bo‘yicha natijalar ({total} ta):",
        reply_markup=anime_list_kb(items, page, total, CATALOG_PER_PAGE, prefix="srch", src="s"),
    )
    await callback.answer()


# -------------------- SEVIMLILAR --------------------


@user_router.message(F.text == "⭐ Sevimlilar")
async def msg_favorites(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    user_id = message.from_user.id
    items, total = await db.list_favorites(user_id=user_id, page=0, per_page=CATALOG_PER_PAGE)
    if not items:
        await message.answer(
            "⭐ Sevimlilar ro‘yxatingiz bo‘sh.\n"
            "Anime sahifasidagi «⭐ Sevimlilarga qo'shish» tugmasi orqali qo‘shishingiz mumkin."
        )
        return
    await message.answer(
        f"⭐ <b>Sevimli animelaringiz</b> ({total} ta):",
        reply_markup=anime_list_kb(items, 0, total, CATALOG_PER_PAGE, prefix="favs", src="f"),
    )


@user_router.callback_query(F.data.startswith("favs:"))
async def cb_favorites(callback: CallbackQuery, db: Database) -> None:
    page = int(callback.data.split(":")[1])
    items, total = await db.list_favorites(
        user_id=callback.from_user.id, page=page, per_page=CATALOG_PER_PAGE
    )
    if not items:
        await render_message(callback, "⭐ Sevimlilar ro‘yxatingiz bo‘sh.")
        await callback.answer()
        return
    await render_message(
        callback,
        f"⭐ <b>Sevimli animelaringiz</b> ({total} ta):",
        reply_markup=anime_list_kb(items, page, total, CATALOG_PER_PAGE, prefix="favs", src="f"),
    )
    await callback.answer()


# -------------------- DAVOM ETISH --------------------


@user_router.message(F.text == "▶️ Davom etish")
async def msg_continue(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    items, total = await db.list_user_progress(
        user_id=message.from_user.id, page=0, per_page=CATALOG_PER_PAGE
    )
    if not items:
        await message.answer(
            "▶️ Siz hali birorta qism tanlamagansiz.\n"
            "Katalog yoki qidiruv orqali anime tanlang — oxirgi tanlagan qismingiz shu yerda saqlanadi."
        )
        return
    await message.answer(
        "▶️ <b>Oxirgi tanlagan qismlaringiz:</b>\nDavom etish uchun keraklisini tanlang:",
        reply_markup=progress_list_kb(items, 0, total, CATALOG_PER_PAGE),
    )


@user_router.callback_query(F.data.startswith("cont:"))
async def cb_continue(callback: CallbackQuery, db: Database) -> None:
    page = int(callback.data.split(":")[1])
    items, total = await db.list_user_progress(
        user_id=callback.from_user.id, page=page, per_page=CATALOG_PER_PAGE
    )
    if not items:
        await render_message(callback, "▶️ Oxirgi tanlangan qismlar mavjud emas.")
        await callback.answer()
        return
    await render_message(
        callback,
        "▶️ <b>Oxirgi tanlagan qismlaringiz:</b>\nDavom etish uchun keraklisini tanlang:",
        reply_markup=progress_list_kb(items, page, total, CATALOG_PER_PAGE),
    )
    await callback.answer()


# -------------------- ANIME SAHIFASI --------------------


def _format_anime_caption(anime: dict, seasons_count: int) -> str:
    alt = f"<i>({h(anime['alt_title'])})</i>\n" if anime.get("alt_title") else ""
    seasons_note = (
        f"📂 <b>Fasllar soni:</b> {seasons_count}"
        if seasons_count > 0
        else "📂 <b>Fasllar:</b> Hozircha qo‘shilmagan"
    )
    return (
        f"🎬 <b>{h(anime['title'])}</b>\n"
        f"{alt}\n"
        f"🎭 <b>Janr:</b> {h(anime['genre'])}\n"
        f"📅 <b>Yil:</b> {h(anime['year'])}\n"
        f"{seasons_note}\n\n"
        f"📝 <b>Tavsif:</b>\n{h(anime['description'])}"
    )


@user_router.callback_query(F.data.startswith("anm:"))
async def cb_anime_detail(callback: CallbackQuery, db: Database) -> None:
    _, anime_id_s, src, src_page_s = callback.data.split(":")
    anime_id = int(anime_id_s)
    src_page = int(src_page_s)

    anime = await db.get_anime(anime_id)
    if not anime:
        await callback.answer("Anime topilmadi.", show_alert=True)
        return

    seasons = await db.list_seasons(anime_id)
    is_fav = await db.is_favorite(callback.from_user.id, anime_id)
    caption = _format_anime_caption(anime, len(seasons))

    await render_message(
        callback,
        text=caption,
        reply_markup=anime_detail_kb(anime_id, seasons, is_fav, src, src_page),
        photo=anime.get("poster_file_id"),
    )
    await callback.answer()


@user_router.callback_query(F.data.startswith("favt:"))
async def cb_toggle_favorite(callback: CallbackQuery, db: Database) -> None:
    _, anime_id_s, src, src_page_s = callback.data.split(":")
    anime_id = int(anime_id_s)
    src_page = int(src_page_s)

    anime = await db.get_anime(anime_id)
    if not anime:
        await callback.answer("Anime topilmadi.", show_alert=True)
        return

    added = await db.toggle_favorite(callback.from_user.id, anime_id)
    seasons = await db.list_seasons(anime_id)

    if callback.message:
        await callback.message.edit_reply_markup(
            reply_markup=anime_detail_kb(anime_id, seasons, added, src, src_page)
        )
    await callback.answer(
        "⭐ Sevimlilarga qo‘shildi!" if added else "💔 Sevimlilardan olib tashlandi."
    )


# -------------------- FASL -> QISMLAR --------------------


@user_router.callback_query(F.data.startswith("ssn:"))
async def cb_season_episodes(callback: CallbackQuery, db: Database) -> None:
    _, season_id_s, ep_page_s, src, src_page_s = callback.data.split(":")
    season_id = int(season_id_s)
    ep_page = int(ep_page_s)
    src_page = int(src_page_s)

    season = await db.get_season(season_id)
    if not season:
        await callback.answer("Fasl topilmadi.", show_alert=True)
        return

    anime = await db.get_anime(season["anime_id"])
    if not anime:
        await callback.answer("Anime topilmadi.", show_alert=True)
        return

    episodes, total = await db.list_episodes(
        season_id=season_id, page=ep_page, per_page=EPISODES_PER_PAGE
    )
    season_title = (
        f"{season['season_number']}-fasl"
        + (f" — {h(season['title'])}" if season.get("title") else "")
    )
    if not episodes:
        text = f"🎬 <b>{h(anime['title'])}</b>\n📂 {season_title}\n\nBu faslga hali qismlar qo‘shilmagan."
    else:
        text = (
            f"🎬 <b>{h(anime['title'])}</b>\n"
            f"📂 {season_title} (jami: {total} qism)\n\n"
            "Tomosha qilish uchun qismni tanlang:"
        )

    await render_message(
        callback,
        text=text,
        reply_markup=episodes_grid_kb(
            anime_id=anime["id"],
            season_id=season_id,
            episodes=episodes,
            ep_page=ep_page,
            total=total,
            per_page=EPISODES_PER_PAGE,
            src=src,
            src_page=src_page,
        ),
    )
    await callback.answer()


# -------------------- QISM SAHIFASI --------------------


@user_router.callback_query(F.data.startswith("ep:"))
async def cb_episode_detail(callback: CallbackQuery, db: Database) -> None:
    _, episode_id_s, ep_page_s, src, src_page_s = callback.data.split(":")
    episode_id = int(episode_id_s)
    ep_page = int(ep_page_s)
    src_page = int(src_page_s)

    episode = await db.get_episode(episode_id)
    if not episode:
        await callback.answer("Qism topilmadi.", show_alert=True)
        return

    season = await db.get_season(episode["season_id"])
    if not season:
        await callback.answer("Fasl topilmadi.", show_alert=True)
        return

    anime = await db.get_anime(season["anime_id"])
    if not anime:
        await callback.answer("Anime topilmadi.", show_alert=True)
        return

    # Oxirgi tanlangan qismni saqlash (tomosha qilingan deb hisoblanmaydi)
    await db.save_last_selected_episode(
        user_id=callback.from_user.id,
        anime_id=anime["id"],
        season_id=season["id"],
        episode_id=episode["id"],
    )

    ep_title = f" — {h(episode['title'])}" if episode.get("title") else ""
    has_url = bool(episode.get("watch_url"))
    has_video = bool(episode.get("telegram_file_id"))

    if has_url:
        status_text = "Rasmiy platformada tomosha qilish uchun «▶️ Tomosha qilish» tugmasini bosing."
    elif has_video:
        status_text = (
            "Bu qism uchun rasmiy havola mavjud emas, biroq ruxsat berilgan video Telegram'da mavjud.\n"
            "Videoni olish uchun «▶️ Tomosha qilish» tugmasini bosing."
        )
    else:
        status_text = "⚠️ Bu qism hozircha mavjud emas (havola ham, video ham kiritilmagan)."

    text = (
        f"🎬 <b>{h(anime['title'])}</b>\n"
        f"📂 {season['season_number']}-fasl | 🎞 <b>{episode['episode_number']}-qism</b>{ep_title}\n\n"
        f"{status_text}"
    )

    await render_message(
        callback,
        text=text,
        reply_markup=episode_detail_kb(
            episode=episode,
            season_id=season["id"],
            ep_page=ep_page,
            src=src,
            src_page=src_page,
        ),
    )
    await callback.answer()


@user_router.callback_query(F.data.startswith("vid:"))
async def cb_send_episode_video(callback: CallbackQuery, db: Database) -> None:
    episode_id = int(callback.data.split(":")[1])
    episode = await db.get_episode(episode_id)
    if not episode or not episode.get("telegram_file_id"):
        await callback.answer("Bu qism uchun video mavjud emas.", show_alert=True)
        return

    season = await db.get_season(episode["season_id"])
    anime = await db.get_anime(season["anime_id"]) if season else None

    caption = (
        f"🎬 <b>{h(anime['title'])}</b> — {season['season_number']}-fasl, {episode['episode_number']}-qism"
        if anime and season
        else f"🎞 {episode['episode_number']}-qism"
    )
    if callback.message:
        await callback.message.answer_video(
            video=episode["telegram_file_id"],
            caption=caption,
        )
    await callback.answer("Video yuborildi.")