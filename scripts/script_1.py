import asyncio
import random
from playwright.async_api import async_playwright, Page
from loguru import logger
from config import TARGET_URL, DELAY_MIN, DELAY_MAX


# =============================================
# Вспомогательные функции — имитация человека
# =============================================

async def human_delay(min_sec: float = DELAY_MIN, max_sec: float = DELAY_MAX):
    """Случайная пауза между действиями"""
    await asyncio.sleep(random.uniform(min_sec, max_sec))


async def is_logged_in(page: Page) -> bool:
    """Проверяем что аккаунт залогинен — ищем блок профиля"""
    try:
        await page.wait_for_selector(".user-drawer-wrapper__header-inner", timeout=10000)
        return True
    except:
        return False


async def random_activity(page: Page, log):
    """Случайная активность на сайте — скроллинг и переходы"""
    log.info("Начинаем случайную активность...")

    for i in range(random.randint(3, 7)):
        action = random.choice(["scroll", "scroll", "scroll", "navigate"])

        if action == "scroll":
            # Плавный скроллинг вниз
            scroll_amount = random.randint(300, 800)
            await page.mouse.wheel(0, scroll_amount)
            log.info(f"Скроллинг на {scroll_amount}px")
            await human_delay(1, 3)

            # Иногда скроллим обратно вверх
            if random.random() > 0.6:
                await page.mouse.wheel(0, -scroll_amount // 2)
                await human_delay(1, 2)

        elif action == "navigate":
            # Переходим по случайной ссылке на странице
            try:
                links = await page.eval_on_selector_all(
                    "a[href]",
                    "els => els.map(el => el.href).filter(h => h.startsWith('https://www.bybit.com') && !h.includes('login') && !h.includes('register'))"
                )
                if links:
                    url = random.choice(links[:10])
                    log.info(f"Переходим на: {url}")
                    await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    await human_delay(3, 6)
            except Exception as e:
                log.warning(f"Не удалось перейти по ссылке: {e}")

        await human_delay(1, 2)

    log.info("Активность завершена")


# =============================================
# Основной скрипт
# =============================================

async def run(account, ws_url: str):
    """
    Script 1 — Проверка входа + случайная активность
    account: объект Account
    ws_url: WebSocket URL от AdsPower
    """
    log = logger.bind(account=account.profile_id, login=account.login)

    async with async_playwright() as p:
        # Подключаемся к браузеру AdsPower
        browser = await p.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0]

        # Ждём загрузки профиля
        log.info("Ждём загрузки профиля...")
        await asyncio.sleep(5)

        # Открываем новую вкладку
        page = await context.new_page()
        await page.bring_to_front()

        try:
            # Шаг 1 — Открываем сайт
            log.info(f"Открываем сайт: {TARGET_URL}")
            await page.goto(TARGET_URL, timeout=60000, wait_until="domcontentloaded")
            await asyncio.sleep(5)

            # Шаг 2 — Проверяем что залогинены
            log.info("Проверяем статус входа...")
            if await is_logged_in(page):
                log.success("Аккаунт залогинен — можно работать!")
            else:
                log.error("Аккаунт НЕ залогинен! Пропускаем активность.")
                await page.screenshot(path=f"logs/not_logged_{account.profile_id}.png")
                return False

            # Шаг 3 — Случайная активность
            await random_activity(page, log)

            log.success("Скрипт завершён успешно")
            return True

        except Exception as e:
            screenshot_path = f"logs/error_{account.profile_id}.png"
            await page.screenshot(path=screenshot_path)
            log.error(f"Ошибка: {e} | скриншот: {screenshot_path}")
            raise

        finally:
            await browser.close()