import warnings
warnings.filterwarnings("ignore")
import requests
import logging
from typing import Optional

logger = logging.getLogger(__name__)

ADSPOWER_BASE_URL = "http://local.adspower.net:50325"


class AdsPowerClient:
    """Клиент для работы с AdsPower Local API"""

    def __init__(self, base_url: str = ADSPOWER_BASE_URL):
        self.base_url = base_url

    def get_profiles(self) -> list[dict]:
        """Получить список всех профилей из AdsPower"""
        try:
            response = requests.get(
                f"{self.base_url}/api/v1/user/list",
                params={"page": 1, "page_size": 100},
                timeout=10
            )
            data = response.json()
            if data.get("code") == 0:
                return data.get("data", {}).get("list", [])
            else:
                logger.error(f"AdsPower ошибка: {data.get('msg')}")
                return []
        except Exception as e:
            logger.error(f"Не удалось получить профили: {e}")
            return []

    def start_profile(self, profile_id: str) -> Optional[dict]:
        """Запустить браузер для профиля, вернуть данные для подключения Playwright"""
        try:
            response = requests.get(
                f"{self.base_url}/api/v1/browser/start",
                params={"user_id": profile_id},
                timeout=30
            )
            data = response.json()
            if data.get("code") == 0:
                ws_url = data["data"]["ws"]["puppeteer"]
                logger.info(f"Профиль {profile_id} запущен: {ws_url}")
                return {
                    "ws_url": ws_url,
                    "profile_id": profile_id
                }
            else:
                logger.error(f"Не удалось запустить профиль {profile_id}: {data.get('msg')}")
                return None
        except Exception as e:
            logger.error(f"Ошибка запуска профиля {profile_id}: {e}")
            return None

    def stop_profile(self, profile_id: str) -> bool:
        """Остановить браузер профиля"""
        try:
            response = requests.get(
                f"{self.base_url}/api/v1/browser/stop",
                params={"user_id": profile_id},
                timeout=10
            )
            data = response.json()
            if data.get("code") == 0:
                logger.info(f"Профиль {profile_id} остановлен")
                return True
            else:
                logger.error(f"Ошибка остановки профиля {profile_id}: {data.get('msg')}")
                return False
        except Exception as e:
            logger.error(f"Ошибка остановки профиля {profile_id}: {e}")
            return False

    def check_status(self, profile_id: str) -> str:
        """Проверить статус профиля: 'Active' или 'Inactive'"""
        try:
            response = requests.get(
                f"{self.base_url}/api/v1/browser/active",
                params={"user_id": profile_id},
                timeout=10
            )
            data = response.json()
            if data.get("code") == 0:
                return data.get("data", {}).get("status", "Inactive")
            return "Inactive"
        except Exception as e:
            logger.error(f"Ошибка проверки статуса {profile_id}: {e}")
            return "Inactive"