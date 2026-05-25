import os
import sys
from loguru import logger
from config import LOGS_DIR, LOG_LEVEL


def get_account_logger(account_id: str, login: str):
    """
    Создаёт отдельный логгер для каждого аккаунта.
    Логи пишутся в файл logs/{account_id}.log
    """
    os.makedirs(LOGS_DIR, exist_ok=True)

    log_file = os.path.join(LOGS_DIR, f"{account_id}.log")

    # Создаём отдельный экземпляр логгера для аккаунта
    account_logger = logger.bind(account=account_id, login=login)

    # Формат лога
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        f"<cyan>[{login}]</cyan> | "
        "<white>{message}</white>"
    )

    # Пишем в файл
    logger.add(
        log_file,
        format=log_format,
        level=LOG_LEVEL,
        filter=lambda record: record["extra"].get("account") == account_id,
        rotation="10 MB",
        retention="7 days",
        encoding="utf-8"
    )

    return account_logger


def setup_console_logger():
    """Настройка общего логгера в консоль"""
    logger.remove()  # Убираем дефолтный
    logger.add(
        sys.stdout,
        format=(
            "<green>{time:HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{extra[account]}</cyan> | "
            "<white>{message}</white>"
        ),
        level=LOG_LEVEL,
        colorize=True
    )