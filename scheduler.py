import asyncio
from datetime import datetime, timedelta
from typing import Callable, Optional
from loguru import logger
from accounts import AccountManager, Account


class AccountScheduler:
    """
    Планировщик для каждого аккаунта.
    Каждый аккаунт работает независимо со своим интервалом.
    """

    def __init__(self, account_manager: AccountManager, script_runner: Callable):
        self.manager = account_manager
        self.script_runner = script_runner  # Функция запуска скрипта
        self.tasks: dict[str, asyncio.Task] = {}  # profile_id -> Task
        self.running = False

    # =============================================
    # Запуск / Остановка планировщика
    # =============================================

    async def start(self):
        """Запустить планировщик для всех активных аккаунтов"""
        self.running = True
        logger.info("Планировщик запущен")

        accounts = self.manager.get_enabled()
        for account in accounts:
            if account.script:
                await self.start_account(account.profile_id)

    async def stop(self):
        """Остановить все задачи"""
        self.running = False
        for profile_id, task in self.tasks.items():
            task.cancel()
            logger.info(f"Задача остановлена: {profile_id}")
        self.tasks.clear()
        logger.info("Планировщик остановлен")

    # =============================================
    # Управление отдельными аккаунтами
    # =============================================

    async def start_account(self, profile_id: str):
        """Запустить таймер для конкретного аккаунта"""
        account = self.manager.get_account(profile_id)
        if not account:
            logger.warning(f"Аккаунт не найден: {profile_id}")
            return

        if profile_id in self.tasks and not self.tasks[profile_id].done():
            logger.warning(f"Аккаунт уже запущен: {profile_id}")
            return

        task = asyncio.create_task(
            self._account_loop(account),
            name=f"account_{profile_id}"
        )
        self.tasks[profile_id] = task
        logger.info(f"Таймер запущен: {account.profile_name} | интервал: {account.interval_minutes} мин")

    async def stop_account(self, profile_id: str):
        """Остановить таймер конкретного аккаунта"""
        task = self.tasks.get(profile_id)
        if task and not task.done():
            task.cancel()
            del self.tasks[profile_id]
            self.manager.set_status(profile_id, "stopped")
            logger.info(f"Аккаунт остановлен: {profile_id}")
        else:
            logger.warning(f"Нет активной задачи для: {profile_id}")

    async def run_now(self, profile_id: str):
        """Запустить скрипт немедленно вне расписания"""
        account = self.manager.get_account(profile_id)
        if not account:
            return
        logger.info(f"Ручной запуск: {account.profile_name}")
        asyncio.create_task(self._run_script(account))

    def get_status(self) -> list[dict]:
        """Получить статус всех задач"""
        result = []
        for account in self.manager.get_all():
            task = self.tasks.get(account.profile_id)
            result.append({
                "profile_id": account.profile_id,
                "profile_name": account.profile_name,
                "login": account.login,
                "script": account.script,
                "interval_minutes": account.interval_minutes,
                "status": account.status,
                "last_run": account.last_run,
                "total_runs": account.total_runs,
                "total_errors": account.total_errors,
                "task_active": task is not None and not task.done()
            })
        return result

    # =============================================
    # Внутренняя логика
    # =============================================

    async def _account_loop(self, account: Account):
        """Основной цикл аккаунта — запускает скрипт по интервалу"""
        while True:
            try:
                await self._run_script(account)

                # Ждём до следующего запуска
                next_run = datetime.now() + timedelta(minutes=account.interval_minutes)
                logger.info(
                    f"[{account.profile_name}] Следующий запуск: "
                    f"{next_run.strftime('%H:%M:%S')} "
                    f"(через {account.interval_minutes} мин)"
                )
                await asyncio.sleep(account.interval_minutes * 60)

            except asyncio.CancelledError:
                logger.info(f"[{account.profile_name}] Задача отменена")
                break
            except Exception as e:
                logger.error(f"[{account.profile_name}] Ошибка в цикле: {e}")
                self.manager.update_account(account.profile_id, total_errors=account.total_errors + 1)
                # При ошибке ждём 1 минуту перед повтором
                await asyncio.sleep(60)

    async def _run_script(self, account: Account):
        """Запустить скрипт для аккаунта и обновить статистику"""
        self.manager.set_status(account.profile_id, "running")
        start_time = datetime.now()

        try:
            await self.script_runner(account)

            # Успех
            self.manager.update_account(
                account.profile_id,
                status="idle",
                last_run=start_time.strftime("%Y-%m-%d %H:%M:%S"),
                total_runs=account.total_runs + 1
            )
            duration = (datetime.now() - start_time).seconds
            logger.success(f"[{account.profile_name}] Скрипт завершён за {duration} сек")

        except Exception as e:
            self.manager.update_account(
                account.profile_id,
                status="error",
                last_run=start_time.strftime("%Y-%m-%d %H:%M:%S"),
                total_errors=account.total_errors + 1
            )
            logger.error(f"[{account.profile_name}] Ошибка скрипта: {e}")
            raise