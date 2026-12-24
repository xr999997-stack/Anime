from typing import Any

import asyncpg


class Database:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.pool: asyncpg.Pool | None = None

    def _get_pool(self) -> asyncpg.Pool:
        if self.pool is None:
            raise RuntimeError("Database pool is not initialized")
        return self.pool

    async def init(self) -> None:
        self.pool = await asyncpg.create_pool(dsn=self.database_url)
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS anime (
                    id SERIAL PRIMARY KEY,
                    title TEXT NOT NULL,
                    alt_title TEXT DEFAULT '',
                    genre TEXT NOT NULL,
                    year INTEGER NOT NULL,
                    description TEXT NOT NULL,
                    poster_file_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS seasons (
                    id SERIAL PRIMARY KEY,
                    anime_id INTEGER NOT NULL REFERENCES anime(id) ON DELETE CASCADE,
                    season_number INTEGER NOT NULL,
                    title TEXT DEFAULT '',
                    UNIQUE(anime_id, season_number)
                );

                CREATE TABLE IF NOT EXISTS episodes (
                    id SERIAL PRIMARY KEY,
                    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
                    episode_number INTEGER NOT NULL,
                    title TEXT DEFAULT '',
                    watch_url TEXT,
                    telegram_file_id TEXT,
                    UNIQUE(season_id, episode_number)
                );

                CREATE TABLE IF NOT EXISTS favorites (
                    user_id BIGINT NOT NULL,
                    anime_id INTEGER NOT NULL REFERENCES anime(id) ON DELETE CASCADE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, anime_id)
                );

                CREATE TABLE IF NOT EXISTS user_progress (
                    user_id BIGINT NOT NULL,
                    anime_id INTEGER NOT NULL REFERENCES anime(id) ON DELETE CASCADE,
                    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
                    episode_id INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, anime_id)
                );
                """
            )

    async def close(self) -> None:
        if self.pool is not None:
            await self.pool.close()
            self.pool = None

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
        async with self._get_pool().acquire() as conn:
            anime_id = await conn.fetchval(
                """
                INSERT INTO anime (title, alt_title, genre, year, description, poster_file_id)
                VALUES ($1, $2, $3, $4, $5, $6)
                RETURNING id
                """,
                title,
                alt_title,
                genre,
                year,
                description,
                poster_file_id,
            )
            return int(anime_id)

    async def get_anime(self, anime_id: int) -> dict[str, Any] | None:
        async with self._get_pool().acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM anime WHERE id = $1", anime_id)
            return dict(row) if row else None

    async def list_anime(self, page: int = 0, per_page: int = 8) -> tuple[list[dict[str, Any]], int]:
        async with self._get_pool().acquire() as conn:
            total = int(await conn.fetchval("SELECT COUNT(*) FROM anime"))
            rows = await conn.fetch(
                """
                SELECT * FROM anime
                ORDER BY LOWER(title) ASC
                LIMIT $1 OFFSET $2
                """,
                per_page,
                page * per_page,
            )
            return [dict(row) for row in rows], total

    async def search_anime(
        self, query: str, page: int = 0, per_page: int = 8
    ) -> tuple[list[dict[str, Any]], int]:
        pattern = f"%{query.strip().lower()}%"
        async with self._get_pool().acquire() as conn:
            total = int(
                await conn.fetchval(
                    """
                    SELECT COUNT(*) FROM anime
                    WHERE LOWER(title) LIKE $1 OR LOWER(alt_title) LIKE $2
                    """,
                    pattern,
                    pattern,
                )
            )
            rows = await conn.fetch(
                """
                SELECT * FROM anime
                WHERE LOWER(title) LIKE $1 OR LOWER(alt_title) LIKE $2
                ORDER BY LOWER(title) ASC
                LIMIT $3 OFFSET $4
                """,
                pattern,
                pattern,
                per_page,
                page * per_page,
            )
            return [dict(row) for row in rows], total

    async def update_anime_field(self, anime_id: int, field: str, value: Any) -> None:
        allowed = {"title", "alt_title", "genre", "year", "description", "poster_file_id"}
        if field not in allowed:
            raise ValueError("Ruxsat etilmagan maydon")
        async with self._get_pool().acquire() as conn:
            await conn.execute(f"UPDATE anime SET {field} = $1 WHERE id = $2", value, anime_id)

    async def delete_anime(self, anime_id: int) -> None:
        async with self._get_pool().acquire() as conn:
            await conn.execute("DELETE FROM anime WHERE id = $1", anime_id)

    # -------------------- SEASONS --------------------

    async def add_season(self, anime_id: int, season_number: int, title: str = "") -> int:
        async with self._get_pool().acquire() as conn:
            season_id = await conn.fetchval(
                """
                INSERT INTO seasons (anime_id, season_number, title)
                VALUES ($1, $2, $3)
                RETURNING id
                """,
                anime_id,
                season_number,
                title,
            )
            return int(season_id)

    async def get_season(self, season_id: int) -> dict[str, Any] | None:
        async with self._get_pool().acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM seasons WHERE id = $1", season_id)
            return dict(row) if row else None

    async def list_seasons(self, anime_id: int) -> list[dict[str, Any]]:
        async with self._get_pool().acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM seasons WHERE anime_id = $1 ORDER BY season_number ASC",
                anime_id,
            )
            return [dict(row) for row in rows]

    async def update_season_field(self, season_id: int, field: str, value: Any) -> None:
        allowed = {"season_number", "title"}
        if field not in allowed:
            raise ValueError("Ruxsat etilmagan maydon")
        async with self._get_pool().acquire() as conn:
            await conn.execute(
                f"UPDATE seasons SET {field} = $1 WHERE id = $2",
                value,
                season_id,
            )

    async def delete_season(self, season_id: int) -> None:
        async with self._get_pool().acquire() as conn:
            await conn.execute("DELETE FROM seasons WHERE id = $1", season_id)

    # -------------------- EPISODES --------------------

    async def add_episode(
        self,
        season_id: int,
        episode_number: int,
        title: str = "",
        watch_url: str | None = None,
        telegram_file_id: str | None = None,
    ) -> int:
        async with self._get_pool().acquire() as conn:
            episode_id = await conn.fetchval(
                """
                INSERT INTO episodes (season_id, episode_number, title, watch_url, telegram_file_id)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING id
                """,
                season_id,
                episode_number,
                title,
                watch_url,
                telegram_file_id,
            )
            return int(episode_id)

    async def get_episode(self, episode_id: int) -> dict[str, Any] | None:
        async with self._get_pool().acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM episodes WHERE id = $1", episode_id)
            return dict(row) if row else None

    async def list_episodes(
        self, season_id: int, page: int = 0, per_page: int = 12
    ) -> tuple[list[dict[str, Any]], int]:
        async with self._get_pool().acquire() as conn:
            total = int(
                await conn.fetchval(
                    "SELECT COUNT(*) FROM episodes WHERE season_id = $1",
                    season_id,
                )
            )
            rows = await conn.fetch(
                """
                SELECT * FROM episodes
                WHERE season_id = $1
                ORDER BY episode_number ASC
                LIMIT $2 OFFSET $3
                """,
                season_id,
                per_page,
                page * per_page,
            )
            return [dict(row) for row in rows], total

    async def update_episode_field(self, episode_id: int, field: str, value: Any) -> None:
        allowed = {"episode_number", "title", "watch_url", "telegram_file_id"}
        if field not in allowed:
            raise ValueError("Ruxsat etilmagan maydon")
        async with self._get_pool().acquire() as conn:
            await conn.execute(
                f"UPDATE episodes SET {field} = $1 WHERE id = $2",
                value,
                episode_id,
            )

    async def delete_episode(self, episode_id: int) -> None:
        async with self._get_pool().acquire() as conn:
            await conn.execute("DELETE FROM episodes WHERE id = $1", episode_id)

    # -------------------- FAVORITES --------------------

    async def is_favorite(self, user_id: int, anime_id: int) -> bool:
        async with self._get_pool().acquire() as conn:
            row = await conn.fetchrow(
                "SELECT 1 FROM favorites WHERE user_id = $1 AND anime_id = $2",
                user_id,
                anime_id,
            )
            return row is not None

    async def toggle_favorite(self, user_id: int, anime_id: int) -> bool:
        async with self._get_pool().acquire() as conn:
            row = await conn.fetchrow(
                "SELECT 1 FROM favorites WHERE user_id = $1 AND anime_id = $2",
                user_id,
                anime_id,
            )
            if row is not None:
                await conn.execute(
                    "DELETE FROM favorites WHERE user_id = $1 AND anime_id = $2",
                    user_id,
                    anime_id,
                )
                return False
            await conn.execute(
                "INSERT INTO favorites (user_id, anime_id) VALUES ($1, $2)",
                user_id,
                anime_id,
            )
            return True

    async def list_favorites(
        self, user_id: int, page: int = 0, per_page: int = 8
    ) -> tuple[list[dict[str, Any]], int]:
        async with self._get_pool().acquire() as conn:
            total = int(
                await conn.fetchval(
                    "SELECT COUNT(*) FROM favorites WHERE user_id = $1",
                    user_id,
                )
            )
            rows = await conn.fetch(
                """
                SELECT a.* FROM anime a
                JOIN favorites f ON f.anime_id = a.id
                WHERE f.user_id = $1
                ORDER BY f.created_at DESC
                LIMIT $2 OFFSET $3
                """,
                user_id,
                per_page,
                page * per_page,
            )
            return [dict(row) for row in rows], total

    # -------------------- USER PROGRESS (OXIRGI TANLANGAN QISM) --------------------

    async def save_last_selected_episode(
        self, user_id: int, anime_id: int, season_id: int, episode_id: int
    ) -> None:
        async with self._get_pool().acquire() as conn:
            await conn.execute(
                """
                INSERT INTO user_progress (user_id, anime_id, season_id, episode_id, updated_at)
                VALUES ($1, $2, $3, $4, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, anime_id) DO UPDATE SET
                    season_id = EXCLUDED.season_id,
                    episode_id = EXCLUDED.episode_id,
                    updated_at = CURRENT_TIMESTAMP
                """,
                user_id,
                anime_id,
                season_id,
                episode_id,
            )

    async def list_user_progress(
        self, user_id: int, page: int = 0, per_page: int = 8
    ) -> tuple[list[dict[str, Any]], int]:
        async with self._get_pool().acquire() as conn:
            total = int(
                await conn.fetchval(
                    "SELECT COUNT(*) FROM user_progress WHERE user_id = $1",
                    user_id,
                )
            )
            rows = await conn.fetch(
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
                WHERE p.user_id = $1
                ORDER BY p.updated_at DESC
                LIMIT $2 OFFSET $3
                """,
                user_id,
                per_page,
                page * per_page,
            )
            return [dict(row) for row in rows], total
