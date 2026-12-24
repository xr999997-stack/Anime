from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: set[int]
    db_path: str


def load_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        raise ValueError("BOT_TOKEN .env faylida topilmadi!")

    raw_admins = os.getenv("ADMIN_IDS", "").strip()
    admin_ids: set[int] = set()
    if raw_admins:
        for item in raw_admins.split(","):
            item = item.strip()
            if item.isdigit():
                admin_ids.add(int(item))

    db_path = os.getenv("DB_PATH", "anime_bot.db").strip() or "anime_bot.db"
    return Config(bot_token=bot_token, admin_ids=admin_ids, db_path=db_path)


config = load_config()
