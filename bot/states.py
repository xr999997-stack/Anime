from aiogram.fsm.state import State, StatesGroup


class SearchState(StatesGroup):
    waiting_for_query = State()


class AdminAddAnime(StatesGroup):
    title = State()
    alt_title = State()
    genre = State()
    year = State()
    description = State()
    poster = State()


class AdminAddSeason(StatesGroup):
    season_number = State()
    title = State()


class AdminAddEpisode(StatesGroup):
    episode_number = State()
    title = State()
    watch_url = State()
    telegram_video = State()


class AdminEditState(StatesGroup):
    waiting_for_value = State()
