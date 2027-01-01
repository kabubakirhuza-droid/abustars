from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AbuStars"
    bot_token: str = ""
    admin_ids: str = ""
    channel_id: str = ""
    reviews_url: str = "https://t.me/abustars_fikrlar"
    webapp_url: str = "http://localhost:8000"

    card_number: str = "8600 0000 0000 0000"
    card_holder: str = "ABUSTARS SHOP"
    min_topup_uzs: int = 10000

    delivery_mode: str = "demo"  # demo | fragment
    fragment_api_url: str = ""
    fragment_api_key: str = ""
    ton_wallet_mnemonic: str = ""

    host: str = "0.0.0.0"
    port: int = 8000
    dev_mode: bool = True
    db_path: str = "abustars.db"

    @property
    def admin_id_list(self) -> List[int]:
        if not self.admin_ids.strip():
            return []
        result = []
        for item in self.admin_ids.split(","):
            item = item.strip()
            if item.isdigit():
                result.append(int(item))
        return result


@lru_cache
def get_settings() -> Settings:
    return Settings()
