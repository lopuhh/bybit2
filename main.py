import asyncio
from loguru import logger
from adspower.client import AdsPowerClient
from accounts import AccountManager, Account
from scripts import script_1
from config import TARGET_URL


async def script_runner(account: Account, ws_url: str):
    """Запускает нужный скрипт в зависимости от account.script"""
    if account.script == "script_1":
        await script_1.run(account, ws_url)
    else:
        logger.warning(f"[{account.profile_name}] Скрипт не задан или не найден: {account.script}")


async def run_account(account: Account, adspower: AdsPowerClient):
    """Запускает один аккаунт: стартует профиль AdsPower → запускает скрипт"""
    log = logger.bind(account=account.profile_id, login=account.login)

    log.info(f"Запускаем профиль AdsPower: {account.profile_name}")
    profile = adspower.start_profile(account.profile_id)

    if not profile:
        log.error("Не удалось запустить профиль AdsPower")
        return

    ws_url = profile["ws_url"]
    log.info(f"Профиль запущен, подключаемся через: {ws_url}")

    try:
        await script_runner(account, ws_url)
    finally:
        adspower.stop_profile(account.profile_id)
        log.info("Профиль остановлен")


async def main():
    logger.info(f"Запуск бота | Сайт: {TARGET_URL}")

    adspower = AdsPowerClient()
    manager = AccountManager()

    # Получаем профили из AdsPower
    profiles = adspower.get_profiles()
    if not profiles:
        logger.error("Профили AdsPower не найдены. Проверь что AdsPower запущен.")
        return

    logger.info(f"Найдено профилей в AdsPower: {len(profiles)}")
    for p in profiles:
        logger.info(f"  → {p.get('name')} | ID: {p.get('user_id')}")

    # Если аккаунтов нет — добавляем тестовый из первого профиля
    if not manager.get_all():
        first = profiles[0]
        manager.add_account(
            profile_id=first["user_id"],
            profile_name=first["name"],
            login="your@email.com",       # ← замени на свой email
            password="yourpassword",       # ← замени на свой пароль
            referral_code="REFCODE123"     # ← замени на свой реф. код (или None)
        )
        manager.update_account(first["user_id"], script="script_1")
        logger.info("Тестовый аккаунт создан")

    # Запускаем все аккаунты у которых задан скрипт
    accounts = [a for a in manager.get_enabled() if a.script]
    if not accounts:
        logger.warning("Нет аккаунтов со скриптом. Задай script в accounts.json")
        return

    logger.info(f"Запускаем {len(accounts)} аккаунт(ов) параллельно...")
    tasks = [run_account(account, adspower) for account in accounts]
    await asyncio.gather(*tasks)

    logger.info("Все аккаунты завершили работу")


if __name__ == "__main__":
    asyncio.run(main())