from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: set[int]
    database_url: str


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

    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise ValueError("DATABASE_URL muhit o‘zgaruvchisida topilmadi!")

    return Config(bot_token=bot_token, admin_ids=admin_ids, database_url=database_url)


config = load_config()
