import json
import os
from dataclasses import dataclass, field, asdict
from typing import Optional
from loguru import logger

ACCOUNTS_FILE = "accounts.json"


@dataclass
class Account:
    """Модель аккаунта"""
    profile_id: str           # ID профиля в AdsPower
    profile_name: str         # Название профиля в AdsPower
    login: str                # Логин на сайте
    password: str             # Пароль на сайте
    referral_code: Optional[str] = None  # Реферальный код
    script: Optional[str] = None        # Назначенный скрипт (script_1, script_2...)
    interval_minutes: int = 60          # Интервал запуска в минутах
    enabled: bool = True                # Включён ли аккаунт
    status: str = "idle"                # idle | running | error | stopped
    last_run: Optional[str] = None      # Время последнего запуска
    total_runs: int = 0                 # Всего запусков
    total_errors: int = 0              # Всего ошибок


class AccountManager:
    """Менеджер аккаунтов — загрузка, сохранение, управление"""

    def __init__(self, file_path: str = ACCOUNTS_FILE):
        self.file_path = file_path
        self.accounts: dict[str, Account] = {}
        self.load()

    def load(self):
        """Загрузить аккаунты из файла"""
        if not os.path.exists(self.file_path):
            logger.info("Файл аккаунтов не найден, создаём новый")
            self.save()
            return

        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.accounts = {
                    k: Account(**v) for k, v in data.items()
                }
            logger.info(f"Загружено аккаунтов: {len(self.accounts)}")
        except Exception as e:
            logger.error(f"Ошибка загрузки аккаунтов: {e}")

    def save(self):
        """Сохранить аккаунты в файл"""
        try:
            with open(self.file_path, "w", encoding="utf-8") as f:
                data = {k: asdict(v) for k, v in self.accounts.items()}
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Ошибка сохранения аккаунтов: {e}")

    def add_account(self, profile_id: str, profile_name: str, login: str, password: str, referral_code: Optional[str] = None) -> Account:
        """Добавить новый аккаунт"""
        account = Account(
            profile_id=profile_id,
            profile_name=profile_name,
            login=login,
            password=password,
            referral_code=referral_code
        )
        self.accounts[profile_id] = account
        self.save()
        logger.info(f"Аккаунт добавлен: {profile_name} ({login}), реф. код: {referral_code or '—'}")
        return account

    def update_account(self, profile_id: str, **kwargs) -> Optional[Account]:
        """Обновить данные аккаунта"""
        account = self.accounts.get(profile_id)
        if not account:
            logger.warning(f"Аккаунт не найден: {profile_id}")
            return None
        for key, value in kwargs.items():
            if hasattr(account, key):
                setattr(account, key, value)
        self.save()
        return account

    def get_account(self, profile_id: str) -> Optional[Account]:
        """Получить аккаунт по ID профиля"""
        return self.accounts.get(profile_id)

    def get_all(self) -> list[Account]:
        """Получить все аккаунты"""
        return list(self.accounts.values())

    def get_enabled(self) -> list[Account]:
        """Получить только активные аккаунты"""
        return [a for a in self.accounts.values() if a.enabled]

    def set_status(self, profile_id: str, status: str):
        """Обновить статус аккаунта"""
        self.update_account(profile_id, status=status)

    def delete_account(self, profile_id: str) -> bool:
        """Удалить аккаунт"""
        if profile_id in self.accounts:
            del self.accounts[profile_id]
            self.save()
            logger.info(f"Аккаунт удалён: {profile_id}")
            return True
        return False