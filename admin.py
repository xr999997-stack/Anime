import asyncpg

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database import Database
from bot.filters import AdminFilter, is_admin
from bot.keyboards.admin_kb import (
    admin_confirm_delete_kb,
    admin_edit_anime_fields_kb,
    admin_edit_episode_fields_kb,
    admin_edit_season_fields_kb,
    admin_entity_menu_kb,
    admin_main_kb,
    admin_select_anime_kb,
    admin_select_episode_kb,
    admin_select_season_kb,
    admin_skip_cancel_kb,
)
from bot.states import AdminAddAnime, AdminAddEpisode, AdminAddSeason, AdminEditState
from bot.utils import h, is_valid_url, render_message

admin_router = Router(name="admin")
# Har bir admin xabari va callback amalida admin huquqi tekshiriladi
admin_router.message.filter(AdminFilter())
admin_router.callback_query.filter(AdminFilter())

ADMIN_PER_PAGE = 8
ADMIN_EP_PER_PAGE = 12


async def _ensure_admin(event: Message | CallbackQuery) -> bool:
    uid = event.from_user.id if event.from_user else None
    if not is_admin(uid):
        if isinstance(event, CallbackQuery):
            await event.answer("⛔ Sizda admin huquqi yo‘q.", show_alert=True)
        else:
            await event.answer("⛔ Sizda admin huquqi yo‘q.")
        return False
    return True


# -------------------- ADMIN MENYU --------------------


@admin_router.message(Command("admin"))
@admin_router.message(F.text == "⚙️ Admin panel")
async def msg_admin_panel(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    await state.clear()
    await message.answer(
        "⚙️ <b>Admin panel</b>\nKerakli amalni tanlang:",
        reply_markup=admin_main_kb(),
    )


@admin_router.callback_query(F.data == "adm:menu")
async def cb_admin_menu(callback: CallbackQuery, state: FSMContext) -> None:
    if not await _ensure_admin(callback):
        return
    await state.clear()
    await render_message(
        callback,
        "⚙️ <b>Admin panel</b>\nKerakli amalni tanlang:",
        reply_markup=admin_main_kb(),
    )
    await callback.answer()


@admin_router.callback_query(F.data == "adm:cancel")
async def cb_admin_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    if not await _ensure_admin(callback):
        return
    await state.clear()
    await render_message(
        callback,
        "❌ Amal bekor qilindi.\n\n⚙️ <b>Admin panel</b>:",
        reply_markup=admin_main_kb(),
    )
    await callback.answer()


@admin_router.callback_query(F.data.in_({"adm:add", "adm:edit", "adm:del"}))
async def cb_admin_action_menu(callback: CallbackQuery) -> None:
    if not await _ensure_admin(callback):
        return
    action = callback.data.split(":")[1]
    titles = {
        "add": "➕ <b>Qo‘shish</b>\nNimani qo‘shmoqchisiz?",
        "edit": "✏️ <b>Tahrirlash</b>\nNimani tahrirlamoqchisiz?",
        "del": "🗑 <b>O‘chirish</b>\nNimani o‘chirmoqchisiz?",
    }
    await render_message(callback, titles[action], reply_markup=admin_entity_menu_kb(action))
    await callback.answer()


# ==================== QO'SHISH: ANIME ====================


@admin_router.callback_query(F.data == "adm:add:anm")
async def cb_add_anime_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not await _ensure_admin(callback):
        return
    await state.clear()
    await state.set_state(AdminAddAnime.title)
    await render_message(
        callback,
        "🎬 <b>Yangi anime qo‘shish</b>\n\n1/6. Anime nomini kiriting:",
        reply_markup=admin_skip_cancel_kb(allow_skip=False),
    )
    await callback.answer()


@admin_router.message(AdminAddAnime.title, F.text)
async def st_add_anime_title(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    await state.update_data(title=message.text.strip())
    await state.set_state(AdminAddAnime.alt_title)
    await message.answer(
        "2/6. Muqobil nomini kiriting (bo‘lmasa «O'tkazib yuborish»ni bosing):",
        reply_markup=admin_skip_cancel_kb(allow_skip=True),
    )


@admin_router.message(AdminAddAnime.alt_title, F.text)
async def st_add_anime_alt(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    await state.update_data(alt_title=message.text.strip())
    await state.set_state(AdminAddAnime.genre)
    await message.answer(
        "3/6. Janrini kiriting (masalan: Ekshen, Fantaziya):",
        reply_markup=admin_skip_cancel_kb(allow_skip=False),
    )


@admin_router.message(AdminAddAnime.genre, F.text)
async def st_add_anime_genre(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    await state.update_data(genre=message.text.strip())
    await state.set_state(AdminAddAnime.year)
    await message.answer(
        "4/6. Chiqarilgan yilini kiriting (masalan: 2023):",
        reply_markup=admin_skip_cancel_kb(allow_skip=False),
    )


@admin_router.message(AdminAddAnime.year, F.text)
async def st_add_anime_year(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    raw = message.text.strip()
    if not raw.isdigit() or not (1950 <= int(raw) <= 2100):
        await message.answer("⚠️ Iltimos, to‘g‘ri yil kiriting (masalan: 2023):")
        return
    await state.update_data(year=int(raw))
    await state.set_state(AdminAddAnime.description)
    await message.answer(
        "5/6. Qisqa tavsifini kiriting:",
        reply_markup=admin_skip_cancel_kb(allow_skip=False),
    )


@admin_router.message(AdminAddAnime.description, F.text)
async def st_add_anime_desc(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    await state.update_data(description=message.text.strip())
    await state.set_state(AdminAddAnime.poster)
    await message.answer(
        "6/6. Poster rasmini yuboring (yoki «O'tkazib yuborish»ni bosing):",
        reply_markup=admin_skip_cancel_kb(allow_skip=True),
    )


@admin_router.message(AdminAddAnime.poster, F.photo)
async def st_add_anime_poster(message: Message, state: FSMContext, db: Database) -> None:
    if not await _ensure_admin(message):
        return
    file_id = message.photo[-1].file_id
    data = await state.get_data()
    anime_id = await db.add_anime(
        title=data["title"],
        alt_title=data.get("alt_title", ""),
        genre=data["genre"],
        year=data["year"],
        description=data["description"],
        poster_file_id=file_id,
    )
    await state.clear()
    await message.answer(
        f"✅ <b>{h(data['title'])}</b> katalogga qo‘shildi! (ID: {anime_id})",
        reply_markup=admin_main_kb(),
    )


# ==================== QO'SHISH / TAHRIRLASH / O'CHIRISH TANLOVI ====================
# action kodlari:
# as = add season, ae = add episode
# ea = edit anime, es = edit season, ee = edit episode
# da = delete anime, ds = delete season, de = delete episode


@admin_router.callback_query(
    F.data.in_(
        {
            "adm:add:ssn",
            "adm:add:ep",
            "adm:edit:anm",
            "adm:edit:ssn",
            "adm:edit:ep",
            "adm:del:anm",
            "adm:del:ssn",
            "adm:del:ep",
        }
    )
)
async def cb_admin_start_anime_pick(callback: CallbackQuery, db: Database) -> None:
    if not await _ensure_admin(callback):
        return
    mapping = {
        "adm:add:ssn": "as",
        "adm:add:ep": "ae",
        "adm:edit:anm": "ea",
        "adm:edit:ssn": "es",
        "adm:edit:ep": "ee",
        "adm:del:anm": "da",
        "adm:del:ssn": "ds",
        "adm:del:ep": "de",
    }
    act = mapping[callback.data]
    await _show_anime_picker(callback, db, act, page=0)
    await callback.answer()


async def _show_anime_picker(
    callback: CallbackQuery, db: Database, action: str, page: int
) -> None:
    items, total = await db.list_anime(page=page, per_page=ADMIN_PER_PAGE)
    if not items:
        await render_message(
            callback,
            "📚 Katalogda hali anime yo‘q. Avval anime qo‘shing.",
            reply_markup=admin_main_kb(),
        )
        return
    await render_message(
        callback,
        "🎬 <b>Animeni tanlang:</b>",
        reply_markup=admin_select_anime_kb(items, action, page, total, ADMIN_PER_PAGE),
    )


@admin_router.callback_query(F.data.startswith("adm:sa:"))
async def cb_admin_anime_page(callback: CallbackQuery, db: Database) -> None:
    if not await _ensure_admin(callback):
        return
    _, _, action, page_s = callback.data.split(":")
    await _show_anime_picker(callback, db, action, int(page_s))
    await callback.answer()


@admin_router.callback_query(F.data.startswith("adm:pa:"))
async def cb_admin_pick_anime(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not await _ensure_admin(callback):
        return
    _, _, action, anime_id_s = callback.data.split(":")
    anime_id = int(anime_id_s)
    anime = await db.get_anime(anime_id)
    if not anime:
        await callback.answer("Anime topilmadi.", show_alert=True)
        return

    if action == "as":
        await state.clear()
        await state.update_data(anime_id=anime_id)
        await state.set_state(AdminAddSeason.season_number)
        await render_message(
            callback,
            f"📂 <b>{h(anime['title'])}</b> uchun yangi fasl\n\n1/2. Fasl raqamini kiriting (masalan: 1):",
            reply_markup=admin_skip_cancel_kb(allow_skip=False),
        )
    elif action == "ea":
        await render_message(
            callback,
            f"✏️ <b>{h(anime['title'])}</b> — qaysi maydonni tahrirlamoqchisiz?",
            reply_markup=admin_edit_anime_fields_kb(anime_id),
        )
    elif action == "da":
        await render_message(
            callback,
            f"🗑 <b>{h(anime['title'])}</b> animesini (barcha fasl va qismlari bilan) o‘chirishni tasdiqlaysizmi?",
            reply_markup=admin_confirm_delete_kb("a", anime_id),
        )
    elif action in {"ae", "es", "ee", "ds", "de"}:
        seasons = await db.list_seasons(anime_id)
        if not seasons:
            await render_message(
                callback,
                f"📂 <b>{h(anime['title'])}</b> uchun hali fasl qo‘shilmagan.",
                reply_markup=admin_main_kb(),
            )
        else:
            await render_message(
                callback,
                f"📂 <b>{h(anime['title'])}</b> — faslni tanlang:",
                reply_markup=admin_select_season_kb(seasons, action, back_action=action),
            )
    await callback.answer()


# ==================== QO'SHISH: FASL ====================


@admin_router.message(AdminAddSeason.season_number, F.text)
async def st_add_season_number(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    raw = message.text.strip()
    if not raw.isdigit() or int(raw) <= 0:
        await message.answer("⚠️ Iltimos, musbat butun son kiriting (masalan: 1):")
        return
    await state.update_data(season_number=int(raw))
    await state.set_state(AdminAddSeason.title)
    await message.answer(
        "2/2. Fasl nomini kiriting (ixtiyoriy, bo‘lmasa «O'tkazib yuborish»ni bosing):",
        reply_markup=admin_skip_cancel_kb(allow_skip=True),
    )


@admin_router.message(AdminAddSeason.title, F.text)
async def st_add_season_title(message: Message, state: FSMContext, db: Database) -> None:
    if not await _ensure_admin(message):
        return
    data = await state.get_data()
    try:
        await db.add_season(
            anime_id=data["anime_id"],
            season_number=data["season_number"],
            title=message.text.strip(),
        )
    except asyncpg.UniqueViolationError:
        await message.answer("⚠️ Bu raqamli fasl allaqachon mavjud. Boshqa raqam kiriting.")
        await state.set_state(AdminAddSeason.season_number)
        return
    await state.clear()
    await message.answer(
        f"✅ {data['season_number']}-fasl muvaffaqiyatli qo‘shildi!",
        reply_markup=admin_main_kb(),
    )


# ==================== FASL TANLASH -> QISM / TAHRIR / O'CHIRISH ====================


@admin_router.callback_query(F.data.startswith("adm:ps:"))
async def cb_admin_pick_season(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not await _ensure_admin(callback):
        return
    _, _, action, season_id_s = callback.data.split(":")
    season_id = int(season_id_s)
    season = await db.get_season(season_id)
    if not season:
        await callback.answer("Fasl topilmadi.", show_alert=True)
        return

    if action == "ae":
        await state.clear()
        await state.update_data(season_id=season_id)
        await state.set_state(AdminAddEpisode.episode_number)
        await render_message(
            callback,
            f"🎞 <b>{season['season_number']}-fasl</b> uchun yangi qism\n\n"
            "1/4. Qism raqamini kiriting (masalan: 1):",
            reply_markup=admin_skip_cancel_kb(allow_skip=False),
        )
    elif action == "es":
        await render_message(
            callback,
            f"✏️ <b>{season['season_number']}-fasl</b> — qaysi maydonni tahrirlamoqchisiz?",
            reply_markup=admin_edit_season_fields_kb(season_id, season["anime_id"]),
        )
    elif action == "ds":
        await render_message(
            callback,
            f"🗑 <b>{season['season_number']}-fasl</b>ni (barcha qismlari bilan) o‘chirishni tasdiqlaysizmi?",
            reply_markup=admin_confirm_delete_kb("s", season_id),
        )
    elif action in {"ee", "de"}:
        await _show_episode_picker(callback, db, action, season_id, season["anime_id"], page=0)
    await callback.answer()


async def _show_episode_picker(
    callback: CallbackQuery,
    db: Database,
    action: str,
    season_id: int,
    anime_id: int,
    page: int,
) -> None:
    episodes, total = await db.list_episodes(season_id, page=page, per_page=ADMIN_EP_PER_PAGE)
    if not episodes:
        await render_message(
            callback,
            "🎞 Bu faslda hali qismlar yo‘q.",
            reply_markup=admin_main_kb(),
        )
        return
    await render_message(
        callback,
        "🎞 <b>Qismni tanlang:</b>",
        reply_markup=admin_select_episode_kb(
            episodes, action, season_id, anime_id, page, total, ADMIN_EP_PER_PAGE
        ),
    )


@admin_router.callback_query(F.data.startswith("adm:se:"))
async def cb_admin_episode_page(callback: CallbackQuery, db: Database) -> None:
    if not await _ensure_admin(callback):
        return
    _, _, action, season_id_s, page_s = callback.data.split(":")
    season = await db.get_season(int(season_id_s))
    if not season:
        await callback.answer("Fasl topilmadi.", show_alert=True)
        return
    await _show_episode_picker(
        callback, db, action, season["id"], season["anime_id"], int(page_s)
    )
    await callback.answer()


@admin_router.callback_query(F.data.startswith("adm:pe:"))
async def cb_admin_pick_episode(callback: CallbackQuery, db: Database) -> None:
    if not await _ensure_admin(callback):
        return
    _, _, action, episode_id_s = callback.data.split(":")
    episode_id = int(episode_id_s)
    ep = await db.get_episode(episode_id)
    if not ep:
        await callback.answer("Qism topilmadi.", show_alert=True)
        return

    if action == "ee":
        await render_message(
            callback,
            f"✏️ <b>{ep['episode_number']}-qism</b> — qaysi maydonni tahrirlamoqchisiz?",
            reply_markup=admin_edit_episode_fields_kb(episode_id, ep["season_id"]),
        )
    elif action == "de":
        await render_message(
            callback,
            f"🗑 <b>{ep['episode_number']}-qism</b>ni o‘chirishni tasdiqlaysizmi?",
            reply_markup=admin_confirm_delete_kb("e", episode_id),
        )
    await callback.answer()


# ==================== QO'SHISH: QISM ====================


@admin_router.message(AdminAddEpisode.episode_number, F.text)
async def st_add_ep_number(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    raw = message.text.strip()
    if not raw.isdigit() or int(raw) <= 0:
        await message.answer("⚠️ Iltimos, musbat butun son kiriting (masalan: 1):")
        return
    await state.update_data(episode_number=int(raw))
    await state.set_state(AdminAddEpisode.title)
    await message.answer(
        "2/4. Qism nomini kiriting (ixtiyoriy, bo‘lmasa «O'tkazib yuborish»ni bosing):",
        reply_markup=admin_skip_cancel_kb(allow_skip=True),
    )


@admin_router.message(AdminAddEpisode.title, F.text)
async def st_add_ep_title(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    await state.update_data(title=message.text.strip())
    await state.set_state(AdminAddEpisode.watch_url)
    await message.answer(
        "3/4. Rasmiy tomosha havolasini kiriting (https://... yoki «O'tkazib yuborish»):",
        reply_markup=admin_skip_cancel_kb(allow_skip=True),
    )


@admin_router.message(AdminAddEpisode.watch_url, F.text)
async def st_add_ep_url(message: Message, state: FSMContext) -> None:
    if not await _ensure_admin(message):
        return
    url = message.text.strip()
    if not is_valid_url(url):
        await message.answer(
            "⚠️ Havola <code>http://</code> yoki <code>https://</code> bilan boshlanishi kerak. Qaytadan kiriting:"
        )
        return
    await state.update_data(watch_url=url)
    await state.set_state(AdminAddEpisode.telegram_video)
    await message.answer(
        "4/4. Tarqatishga ruxsat berilgan video faylini yuboring (ixtiyoriy, bo‘lmasa «O'tkazib yuborish»ni bosing):",
        reply_markup=admin_skip_cancel_kb(allow_skip=True),
    )


@admin_router.message(AdminAddEpisode.telegram_video, F.video)
async def st_add_ep_video(message: Message, state: FSMContext, db: Database) -> None:
    if not await _ensure_admin(message):
        return
    await _save_new_episode(message, state, db, telegram_file_id=message.video.file_id)


async def _save_new_episode(
    target: Message | CallbackQuery,
    state: FSMContext,
    db: Database,
    telegram_file_id: str | None,
) -> None:
    data = await state.get_data()
    try:
        await db.add_episode(
            season_id=data["season_id"],
            episode_number=data["episode_number"],
            title=data.get("title", ""),
            watch_url=data.get("watch_url"),
            telegram_file_id=telegram_file_id,
        )
    except asyncpg.UniqueViolationError:
        err = "⚠️ Bu raqamli qism ushbu faslda allaqachon mavjud."
        if isinstance(target, CallbackQuery):
            await render_message(target, err, reply_markup=admin_main_kb())
        else:
            await target.answer(err, reply_markup=admin_main_kb())
        await state.clear()
        return

    await state.clear()
    msg_text = f"✅ {data['episode_number']}-qism muvaffaqiyatli qo‘shildi!"
    if isinstance(target, CallbackQuery):
        await render_message(target, msg_text, reply_markup=admin_main_kb())
    else:
        await target.answer(msg_text, reply_markup=admin_main_kb())


# ==================== O'TKAZIB YUBORISH (SKIP) ====================


@admin_router.callback_query(F.data == "adm:skip")
async def cb_admin_skip(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not await _ensure_admin(callback):
        return
    current = await state.get_state()

    if current == AdminAddAnime.alt_title.state:
        await state.update_data(alt_title="")
        await state.set_state(AdminAddAnime.genre)
        await render_message(
            callback,
            "3/6. Janrini kiriting (masalan: Ekshen, Fantaziya):",
            reply_markup=admin_skip_cancel_kb(allow_skip=False),
        )
    elif current == AdminAddAnime.poster.state:
        data = await state.get_data()
        anime_id = await db.add_anime(
            title=data["title"],
            alt_title=data.get("alt_title", ""),
            genre=data["genre"],
            year=data["year"],
            description=data["description"],
            poster_file_id=None,
        )
        await state.clear()
        await render_message(
            callback,
            f"✅ <b>{h(data['title'])}</b> katalogga qo‘shildi! (ID: {anime_id})",
            reply_markup=admin_main_kb(),
        )
    elif current == AdminAddSeason.title.state:
        data = await state.get_data()
        try:
            await db.add_season(data["anime_id"], data["season_number"], "")
            await state.clear()
            await render_message(
                callback,
                f"✅ {data['season_number']}-fasl muvaffaqiyatli qo‘shildi!",
                reply_markup=admin_main_kb(),
            )
        except asyncpg.UniqueViolationError:
            await state.clear()
            await render_message(
                callback,
                "⚠️ Bu raqamli fasl allaqachon mavjud.",
                reply_markup=admin_main_kb(),
            )
    elif current == AdminAddEpisode.title.state:
        await state.update_data(title="")
        await state.set_state(AdminAddEpisode.watch_url)
        await render_message(
            callback,
            "3/4. Rasmiy tomosha havolasini kiriting (https://... yoki «O'tkazib yuborish»):",
            reply_markup=admin_skip_cancel_kb(allow_skip=True),
        )
    elif current == AdminAddEpisode.watch_url.state:
        await state.update_data(watch_url=None)
        await state.set_state(AdminAddEpisode.telegram_video)
        await render_message(
            callback,
            "4/4. Tarqatishga ruxsat berilgan video faylini yuboring (yoki «O'tkazib yuborish»):",
            reply_markup=admin_skip_cancel_kb(allow_skip=True),
        )
    elif current == AdminAddEpisode.telegram_video.state:
        await _save_new_episode(callback, state, db, telegram_file_id=None)
    elif current == AdminEditState.waiting_for_value.state:
        data = await state.get_data()
        entity = data["edit_entity"]
        entity_id = data["edit_id"]
        field = data["edit_field"]
        if entity == "a":
            await db.update_anime_field(entity_id, field, None if field == "poster_file_id" else "")
        elif entity == "s":
            await db.update_season_field(entity_id, field, "")
        elif entity == "e":
            await db.update_episode_field(
                entity_id,
                field,
                None if field in {"watch_url", "telegram_file_id"} else "",
            )
        await state.clear()
        await render_message(
            callback,
            "✅ Maydon tozalandi (bo‘sh qoldirildi).",
            reply_markup=admin_main_kb(),
        )

    await callback.answer()


# ==================== TAHRIRLASH ====================


@admin_router.callback_query(F.data.startswith(("adm:efa:", "adm:efs:", "adm:efe:")))
async def cb_admin_edit_field_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not await _ensure_admin(callback):
        return
    parts = callback.data.split(":")
    entity_map = {"efa": "a", "efs": "s", "efe": "e"}
    entity = entity_map[parts[1]]
    entity_id = int(parts[2])
    field = parts[3]

    await state.clear()
    await state.update_data(edit_entity=entity, edit_id=entity_id, edit_field=field)
    await state.set_state(AdminEditState.waiting_for_value)

    prompts = {
        "title": "Yangi nomni kiriting:",
        "alt_title": "Yangi muqobil nomni kiriting (tozalash uchun «O'tkazib yuborish»):",
        "genre": "Yangi janrni kiriting:",
        "year": "Yangi yilni kiriting (masalan: 2024):",
        "description": "Yangi tavsifni kiriting:",
        "poster_file_id": "Yangi poster rasmini yuboring (o‘chirish uchun «O'tkazib yuborish»):",
        "season_number": "Yangi fasl raqamini kiriting:",
        "episode_number": "Yangi qism raqamini kiriting:",
        "watch_url": "Yangi rasmiy havolani kiriting (o‘chirish uchun «O'tkazib yuborish»):",
        "telegram_file_id": "Yangi video faylini yuboring (o‘chirish uchun «O'tkazib yuborish»):",
    }
    skippable = field in {"alt_title", "poster_file_id", "watch_url", "telegram_file_id"} or (
        entity in {"s", "e"} and field == "title"
    )
    await render_message(
        callback,
        f"✏️ {prompts[field]}",
        reply_markup=admin_skip_cancel_kb(allow_skip=skippable),
    )
    await callback.answer()


@admin_router.message(AdminEditState.waiting_for_value)
async def st_admin_edit_value(message: Message, state: FSMContext, db: Database) -> None:
    if not await _ensure_admin(message):
        return
    data = await state.get_data()
    entity = data["edit_entity"]
    entity_id = data["edit_id"]
    field = data["edit_field"]

    value: str | int | None
    if field == "poster_file_id":
        if not message.photo:
            await message.answer("⚠️ Iltimos, rasm yuboring.")
            return
        value = message.photo[-1].file_id
    elif field == "telegram_file_id":
        if not message.video:
            await message.answer("⚠️ Iltimos, video yuboring.")
            return
        value = message.video.file_id
    else:
        if not message.text:
            await message.answer("⚠️ Iltimos, matn kiriting.")
            return
        text = message.text.strip()
        if field in {"year", "season_number", "episode_number"}:
            if not text.isdigit() or int(text) <= 0:
                await message.answer("⚠️ Iltimos, to‘g‘ri musbat son kiriting.")
                return
            value = int(text)
        elif field == "watch_url":
            if not is_valid_url(text):
                await message.answer("⚠️ Havola http:// yoki https:// bilan boshlanishi kerak.")
                return
            value = text
        else:
            value = text

    try:
        if entity == "a":
            await db.update_anime_field(entity_id, field, value)
        elif entity == "s":
            await db.update_season_field(entity_id, field, value)
        elif entity == "e":
            await db.update_episode_field(entity_id, field, value)
    except asyncpg.UniqueViolationError:
        await message.answer("⚠️ Bu raqam allaqachon band. Boshqa qiymat kiriting.")
        return

    await state.clear()
    await message.answer("✅ Ma’lumot muvaffaqiyatli yangilandi!", reply_markup=admin_main_kb())


# ==================== O'CHIRISHNI TASDIQLASH ====================


@admin_router.callback_query(F.data.startswith("adm:cdel:"))
async def cb_admin_confirm_delete(callback: CallbackQuery, db: Database) -> None:
    if not await _ensure_admin(callback):
        return
    _, _, entity, entity_id_s = callback.data.split(":")
    entity_id = int(entity_id_s)

    if entity == "a":
        await db.delete_anime(entity_id)
        msg = "🗑 Anime muvaffaqiyatli o‘chirildi."
    elif entity == "s":
        await db.delete_season(entity_id)
        msg = "🗑 Fasl muvaffaqiyatli o‘chirildi."
    elif entity == "e":
        await db.delete_episode(entity_id)
        msg = "🗑 Qism muvaffaqiyatli o‘chirildi."
    else:
        await callback.answer("Noma’lum amal.", show_alert=True)
        return

    await render_message(callback, msg, reply_markup=admin_main_kb())
    await callback.answer("O‘chirildi.")