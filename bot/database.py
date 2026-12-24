from typing import Any
import aiosqlite


class Database:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    async def _connect(self) -> aiosqlite.Connection:
        conn = await aiosqlite.connect(self.db_path)
        conn.row_factory = aiosqlite.Row
        await conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    async def init(self) -> None:
        conn = await self._connect()
        try:
            await conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS anime (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    alt_title TEXT DEFAULT '',
                    genre TEXT NOT NULL,
                    year INTEGER NOT NULL,
                    description TEXT NOT NULL,
                    poster_file_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS seasons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    anime_id INTEGER NOT NULL REFERENCES anime(id) ON DELETE CASCADE,
                    season_number INTEGER NOT NULL,
                    title TEXT DEFAULT '',
                    UNIQUE(anime_id, season_number)
                );

                CREATE TABLE IF NOT EXISTS episodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
                    episode_number INTEGER NOT NULL,
                    title TEXT DEFAULT '',
                    watch_url TEXT,
                    telegram_file_id TEXT,
                    UNIQUE(season_id, episode_number)
                );

                CREATE TABLE IF NOT EXISTS favorites (
                    user_id INTEGER NOT NULL,
                    anime_id INTEGER NOT NULL REFERENCES anime(id) ON DELETE CASCADE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, anime_id)
                );

                CREATE TABLE IF NOT EXISTS user_progress (
                    user_id INTEGER NOT NULL,
                    anime_id INTEGER NOT NULL REFERENCES anime(id) ON DELETE CASCADE,
                    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
                    episode_id INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, anime_id)
                );
                """
            )
            await conn.commit()
        finally:
            await conn.close()

    # -------------------- ANIME --------------------

    async def add_anime(
        self,
        title: str,
        alt_title: str,
        genre: str,
        year: int,
        description: str,
        poster_file_id: str | None = None,
    ) -> int:
        conn = await self._connect()
        try:
            cur = await conn.execute(
                """
                INSERT INTO anime (title, alt_title, genre, year, description, poster_file_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (title, alt_title, genre, year, description, poster_file_id),
            )
            await conn.commit()
            return int(cur.lastrowid)
        finally:
            await conn.close()

    async def get_anime(self, anime_id: int) -> dict[str, Any] | None:
        conn = await self._connect()
        try:
            cur = await conn.execute("SELECT * FROM anime WHERE id = ?", (anime_id,))
            row = await cur.fetchone()
            return dict(row) if row else None
        finally:
            await conn.close()

    async def list_anime(self, page: int = 0, per_page: int = 8) -> tuple[list[dict[str, Any]], int]:
        conn = await self._connect()
        try:
            cur_cnt = await conn.execute("SELECT COUNT(*) AS cnt FROM anime")
            total = int((await cur_cnt.fetchone())["cnt"])
            cur = await conn.execute(
                "SELECT * FROM anime ORDER BY title COLLATE NOCASE ASC LIMIT ? OFFSET ?",
                (per_page, page * per_page),
            )
            rows = [dict(r) for r in await cur.fetchall()]
            return rows, total
        finally:
            await conn.close()

    async def search_anime(
        self, query: str, page: int = 0, per_page: int = 8
    ) -> tuple[list[dict[str, Any]], int]:
        pattern = f"%{query.strip().lower()}%"
        conn = await self._connect()
        try:
            cur_cnt = await conn.execute(
                """
                SELECT COUNT(*) AS cnt FROM anime
                WHERE LOWER(title) LIKE ? OR LOWER(alt_title) LIKE ?
                """,
                (pattern, pattern),
            )
            total = int((await cur_cnt.fetchone())["cnt"])
            cur = await conn.execute(
                """
                SELECT * FROM anime
                WHERE LOWER(title) LIKE ? OR LOWER(alt_title) LIKE ?
                ORDER BY title COLLATE NOCASE ASC
                LIMIT ? OFFSET ?
                """,
                (pattern, pattern, per_page, page * per_page),
            )
            rows = [dict(r) for r in await cur.fetchall()]
            return rows, total
        finally:
            await conn.close()

    async def update_anime_field(self, anime_id: int, field: str, value: Any) -> None:
        allowed = {"title", "alt_title", "genre", "year", "description", "poster_file_id"}
        if field not in allowed:
            raise ValueError("Ruxsat etilmagan maydon")
        conn = await self._connect()
        try:
            await conn.execute(f"UPDATE anime SET {field} = ? WHERE id = ?", (value, anime_id))
            await conn.commit()
        finally:
            await conn.close()

    async def delete_anime(self, anime_id: int) -> None:
        conn = await self._connect()
        try:
            await conn.execute("DELETE FROM anime WHERE id = ?", (anime_id,))
            await conn.commit()
        finally:
            await conn.close()

    # -------------------- SEASONS --------------------

    async def add_season(self, anime_id: int, season_number: int, title: str = "") -> int:
        conn = await self._connect()
        try:
            cur = await conn.execute(
                "INSERT INTO seasons (anime_id, season_number, title) VALUES (?, ?, ?)",
                (anime_id, season_number, title),
            )
            await conn.commit()
            return int(cur.lastrowid)
        finally:
            await conn.close()

    async def get_season(self, season_id: int) -> dict[str, Any] | None:
        conn = await self._connect()
        try:
            cur = await conn.execute("SELECT * FROM seasons WHERE id = ?", (season_id,))
            row = await cur.fetchone()
            return dict(row) if row else None
        finally:
            await conn.close()

    async def list_seasons(self, anime_id: int) -> list[dict[str, Any]]:
        conn = await self._connect()
        try:
            cur = await conn.execute(
                "SELECT * FROM seasons WHERE anime_id = ? ORDER BY season_number ASC",
                (anime_id,),
            )
            return [dict(r) for r in await cur.fetchall()]
        finally:
            await conn.close()

    async def update_season_field(self, season_id: int, field: str, value: Any) -> None:
        allowed = {"season_number", "title"}
        if field not in allowed:
            raise ValueError("Ruxsat etilmagan maydon")
        conn = await self._connect()
        try:
            await conn.execute(f"UPDATE seasons SET {field} = ? WHERE id = ?", (value, season_id))
            await conn.commit()
        finally:
            await conn.close()

    async def delete_season(self, season_id: int) -> None:
        conn = await self._connect()
        try:
            await conn.execute("DELETE FROM seasons WHERE id = ?", (season_id,))
            await conn.commit()
        finally:
            await conn.close()

    # -------------------- EPISODES --------------------

    async def add_episode(
        self,
        season_id: int,
        episode_number: int,
        title: str = "",
        watch_url: str | None = None,
        telegram_file_id: str | None = None,
    ) -> int:
        conn = await self._connect()
        try:
            cur = await conn.execute(
                """
                INSERT INTO episodes (season_id, episode_number, title, watch_url, telegram_file_id)
                VALUES (?, ?, ?, ?, ?)
                """,
                (season_id, episode_number, title, watch_url, telegram_file_id),
            )
            await conn.commit()
            return int(cur.lastrowid)
        finally:
            await conn.close()

    async def get_episode(self, episode_id: int) -> dict[str, Any] | None:
        conn = await self._connect()
        try:
            cur = await conn.execute("SELECT * FROM episodes WHERE id = ?", (episode_id,))
            row = await cur.fetchone()
            return dict(row) if row else None
        finally:
            await conn.close()

    async def list_episodes(
        self, season_id: int, page: int = 0, per_page: int = 12
    ) -> tuple[list[dict[str, Any]], int]:
        conn = await self._connect()
        try:
            cur_cnt = await conn.execute(
                "SELECT COUNT(*) AS cnt FROM episodes WHERE season_id = ?", (season_id,)
            )
            total = int((await cur_cnt.fetchone())["cnt"])
            cur = await conn.execute(
                """
                SELECT * FROM episodes
                WHERE season_id = ?
                ORDER BY episode_number ASC
                LIMIT ? OFFSET ?
                """,
                (season_id, per_page, page * per_page),
            )
            rows = [dict(r) for r in await cur.fetchall()]
            return rows, total
        finally:
            await conn.close()

    async def update_episode_field(self, episode_id: int, field: str, value: Any) -> None:
        allowed = {"episode_number", "title", "watch_url", "telegram_file_id"}
        if field not in allowed:
            raise ValueError("Ruxsat etilmagan maydon")
        conn = await self._connect()
        try:
            await conn.execute(f"UPDATE episodes SET {field} = ? WHERE id = ?", (value, episode_id))
            await conn.commit()
        finally:
            await conn.close()

    async def delete_episode(self, episode_id: int) -> None:
        conn = await self._connect()
        try:
            await conn.execute("DELETE FROM episodes WHERE id = ?", (episode_id,))
            await conn.commit()
        finally:
            await conn.close()

    # -------------------- FAVORITES --------------------

    async def is_favorite(self, user_id: int, anime_id: int) -> bool:
        conn = await self._connect()
        try:
            cur = await conn.execute(
                "SELECT 1 FROM favorites WHERE user_id = ? AND anime_id = ?",
                (user_id, anime_id),
            )
            return (await cur.fetchone()) is not None
        finally:
            await conn.close()

    async def toggle_favorite(self, user_id: int, anime_id: int) -> bool:
        conn = await self._connect()
        try:
            cur = await conn.execute(
                "SELECT 1 FROM favorites WHERE user_id = ? AND anime_id = ?",
                (user_id, anime_id),
            )
            exists = (await cur.fetchone()) is not None
            if exists:
                await conn.execute(
                    "DELETE FROM favorites WHERE user_id = ? AND anime_id = ?",
                    (user_id, anime_id),
                )
                await conn.commit()
                return False
            await conn.execute(
                "INSERT INTO favorites (user_id, anime_id) VALUES (?, ?)",
                (user_id, anime_id),
            )
            await conn.commit()
            return True
        finally:
            await conn.close()

    async def list_favorites(
        self, user_id: int, page: int = 0, per_page: int = 8
    ) -> tuple[list[dict[str, Any]], int]:
        conn = await self._connect()
        try:
            cur_cnt = await conn.execute(
                "SELECT COUNT(*) AS cnt FROM favorites WHERE user_id = ?", (user_id,)
            )
            total = int((await cur_cnt.fetchone())["cnt"])
            cur = await conn.execute(
                """
                SELECT a.* FROM anime a
                JOIN favorites f ON f.anime_id = a.id
                WHERE f.user_id = ?
                ORDER BY f.created_at DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, per_page, page * per_page),
            )
            rows = [dict(r) for r in await cur.fetchall()]
            return rows, total
        finally:
            await conn.close()

    # -------------------- USER PROGRESS (OXIRGI TANLANGAN QISM) --------------------

    async def save_last_selected_episode(
        self, user_id: int, anime_id: int, season_id: int, episode_id: int
    ) -> None:
        """Foydalanuvchi oxirgi tanlagan qismni saqlaydi (tomosha qilingan deb belgilamaydi)."""
        conn = await self._connect()
        try:
            await conn.execute(
                """
                INSERT INTO user_progress (user_id, anime_id, season_id, episode_id, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, anime_id) DO UPDATE SET
                    season_id = excluded.season_id,
                    episode_id = excluded.episode_id,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (user_id, anime_id, season_id, episode_id),
            )
            await conn.commit()
        finally:
            await conn.close()

    async def list_user_progress(
        self, user_id: int, page: int = 0, per_page: int = 8
    ) -> tuple[list[dict[str, Any]], int]:
        conn = await self._connect()
        try:
            cur_cnt = await conn.execute(
                "SELECT COUNT(*) AS cnt FROM user_progress WHERE user_id = ?", (user_id,)
            )
            total = int((await cur_cnt.fetchone())["cnt"])
            cur = await conn.execute(
                """
                SELECT
                    p.anime_id,
                    p.season_id,
                    p.episode_id,
                    a.title AS anime_title,
                    s.season_number,
                    e.episode_number
                FROM user_progress p
                JOIN anime a ON a.id = p.anime_id
                JOIN seasons s ON s.id = p.season_id
                JOIN episodes e ON e.id = p.episode_id
                WHERE p.user_id = ?
                ORDER BY p.updated_at DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, per_page, page * per_page),
            )
            rows = [dict(r) for r in await cur.fetchall()]
            return rows, total
        finally:
            await conn.close()
