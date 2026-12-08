"""Общие хелперы для UI-тестов YouGile."""
import random
import time
from pathlib import Path

import requests
from playwright.sync_api import Locator, Page, TimeoutError as PlaywrightTimeoutError

ID_ERROR_TEXT = "Проект с таким ID уже существует"
SHOTS_DIR = Path(__file__).resolve().parent.parent / "screenshots"


def shot_path(name: str) -> Path:
    """Путь к снимку отладки; папка создаётся по мере надобности."""
    SHOTS_DIR.mkdir(exist_ok=True)
    return SHOTS_DIR / f"{name}.png"


def debug(page: Page, message: str, name: str = "debug") -> None:
    """Сохраняет скриншот и печатает aria-snapshot страницы в консоль."""
    page.screenshot(path=str(shot_path(name)), full_page=True)
    print(f"\n=== {message} ===")
    print(page.locator("body").aria_snapshot())


def click_first_visible(
    page: Page,
    candidates: list[Locator],
    what: str,
    shot_name: str = "debug",
) -> None:
    """Кликает первый доступный локатор (обычный клик, затем force), иначе падает со скриншотом."""
    for locator in candidates:
        try:
            locator.click(timeout=3000)
            return
        except PlaywrightTimeoutError:
            continue
    for locator in candidates:
        try:
            locator.click(timeout=3000, force=True)
            return
        except PlaywrightTimeoutError:
            continue
    debug(page, f"{what} не найдено; снимок страницы", shot_name)
    raise AssertionError(
        f"{what} не найдено — снимок: {shot_path(shot_name)}, aria-snapshot выше в консоли"
    )


def list_projects(session: requests.Session) -> list[dict]:
    """Возвращает список проектов, поддерживая оба формата ответа API (список и объект)."""
    resp = session.get(f"{session.base_url}/projects", params={"limit": 1000})
    if not resp.ok:
        return []
    data = resp.json()
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("content") or data.get("data") or []
    return []


def unique_title(prefix: str) -> str:
    """Уникальное название сущности, чтобы повторные прогоны не конфликтовали."""
    return f"{prefix}-{time.strftime('%Y%m%d-%H%M%S')}"


def generate_prefix() -> str:
    """Короткий случайный ID-префикс (5 символов): поле режет более длинные значения,
    а метки времени на одинаковых секундах давали коллизии."""
    return f"U{random.randint(1000, 9999)}"
