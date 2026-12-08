import re
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import allure
import pytest
from playwright.sync_api import Locator, Page, TimeoutError as PlaywrightTimeoutError, expect

from helpers.api_client import ApiClient

DEBUG_SHOT = Path(__file__).parent / "ui02_debug.png"


def _debug(page: Page, message: str) -> None:
    """Сохраняет скриншот и печатает aria-snapshot страницы в консоль."""
    page.screenshot(path=str(DEBUG_SHOT), full_page=True)
    print(f"\n=== {message} ===")
    print(page.locator("body").aria_snapshot())


def _click_first_visible(page: Page, candidates: list[Locator], what: str) -> None:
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
    _debug(page, f"{what} не найдено; снимок страницы")
    raise AssertionError(f"{what} не найдено — снимок: {DEBUG_SHOT}, aria-snapshot выше в консоли")


def _list_projects(session: ApiClient) -> list[dict[str, Any]]:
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


@pytest.fixture
def unique_title() -> str:
    """Уникальное название проекта, чтобы повторные прогоны не конфликтовали."""
    return f"UI-02-проект-{time.strftime('%Y%m%d-%H%M%S')}"


@pytest.fixture
def created_project(
    logged_in_page: Page,
    session: ApiClient,
    unique_title: str,
) -> Iterator[Page]:
    """Создаёт проект с валидным названием через UI и удаляет его после теста."""
    page = logged_in_page
    page.set_default_timeout(8000)

    # Список проектов до теста — для очистки новых после него
    with allure.step("Фиксация списка проектов до теста"):
        before: set[str] = {p["id"] for p in _list_projects(session)}

    # 1. Открываем рабочую область
    with allure.step("Открытие рабочей области YouGile"):
        page.goto("https://ru.yougile.com/team/")

    # 2. «Добавить проект» → ждём меню шаблонов → «Проект с задачами».
    #    Меню иногда не открывается с первого клика — ретраим до 3 раз
    with allure.step("Открытие меню шаблонов «Добавить проект» → «Проект с задачами»"):
        template_opened = False
        for _attempt in range(3):
            _click_first_visible(
                page,
                [
                    page.get_by_text("Добавить проект").first,
                    page.get_by_text("Добавить проект").first.locator("xpath=.."),
                    page.get_by_role("button", name="Добавить проект"),
                ],
                "Кнопка «Добавить проект»",
            )
            try:
                template = page.get_by_text("Проект с задачами").first
                template.click(timeout=5000)
                template_opened = True
                break
            except PlaywrightTimeoutError:
                # Меню не открылось (или закрылось) — пробуем ещё раз
                page.wait_for_timeout(1000)
        if not template_opened:
            _debug(page, "Меню шаблонов не открылось; снимок страницы")
            raise AssertionError(f"Шаблон «Проект с задачами» не найден — снимок: {DEBUG_SHOT}")
        page.wait_for_timeout(1500)

    # 3. Название проекта (плейсхолдер «Введите название проекта…»)
    with allure.step(f"Ввод названия проекта «{unique_title}»"):
        title_candidates = [
            page.get_by_placeholder("Введите название проекта…").first,
            page.get_by_placeholder(re.compile(r"название проекта", re.IGNORECASE)).first,
            page.get_by_placeholder(re.compile(r"[Нн]азвание|[Ии]мя")).first,
        ]
        title_input: Locator | None = None
        for input_locator in title_candidates:
            try:
                input_locator.click(timeout=2500)
                input_locator.fill(unique_title, timeout=2500)
                title_input = input_locator
                break
            except PlaywrightTimeoutError:
                continue
        if title_input is None:
            _debug(page, "Поле названия проекта не найдено; снимок страницы")
            raise AssertionError(f"Поле названия проекта не найдено — снимок: {DEBUG_SHOT}")

    # 4. Уникальный ID-префикс: автогенерированный («UI0») уже занят прошлыми прогонами.
    #    У поля нет плейсхолдера — ищем как второй input после подписи «ID-префикс проекта»
    with allure.step("Ввод уникального ID-префикса"):
        prefix = f"U{time.strftime('%H%M%S')}"
        prefix_locator = (
            page.get_by_text("ID-префикс проекта").locator("xpath=following::input").nth(1)
        )
        filled_prefix = False
        try:
            prefix_locator.click(timeout=2000)
            prefix_locator.fill(prefix, timeout=2000)
            filled_prefix = True
        except PlaywrightTimeoutError:
            # Запасной ход: Tab из поля названия переводит курсор в поле префикса
            try:
                title_input.click(timeout=2000)
                page.keyboard.press("Tab")
                page.wait_for_timeout(300)
                page.keyboard.press("Control+A")
                page.keyboard.type(prefix)
                filled_prefix = True
            except PlaywrightTimeoutError:
                pass
        if not filled_prefix:
            _debug(page, "Поле ID-префикса не найдено; снимок страницы")
            raise AssertionError(f"Поле ID-префикса не найдено — снимок: {DEBUG_SHOT}")

    # 5. Ждём исчезновения ошибки «Проект с таким ID уже существует»
    with allure.step("Проверка отсутствия ошибки дублирования ID-префикса"):
        page.wait_for_timeout(1000)
        if page.get_by_text("Проект с таким ID уже существует").count() > 0:
            _debug(page, "Ошибка ID-префикса не исчезла; снимок страницы")
            raise AssertionError("Ошибка «Проект с таким ID уже существует» не ушла — см. снимок")

    # 6. Подтверждаем создание кнопкой формы
    with allure.step("Подтверждение создания проекта кнопкой формы"):
        _click_first_visible(
            page,
            [
                page.get_by_role("button", name="Добавить проект с задачами"),
                page.get_by_role("button", name="Добавить"),
            ],
            "Кнопка «Добавить проект с задачами»",
        )
        page.wait_for_timeout(2000)

    # 7. Ожидаемый результат: проект создан и его название видно на странице
    with allure.step("Проверка: проект создан и название видно на странице"):
        try:
            expect(page.get_by_text(unique_title).first).to_be_visible(timeout=10000)
        except PlaywrightTimeoutError:
            _debug(page, "Проект не создан или не отображается; снимок страницы")
            raise AssertionError(f"Проект «{unique_title}» не создан — снимок: {DEBUG_SHOT}")

    yield page

    # 8. Постусловие: удаляем все проекты, созданные за тест
    with allure.step("Постусловие: удаление проектов, созданных за тест"):
        for item in _list_projects(session):
            if item.get("id") not in before:
                session.delete(f"{session.base_url}/projects/{item['id']}")


@allure.feature("UI: проекты")
@allure.story("Позитивные сценарии")
@allure.title("YG-UI-02: создание проекта с валидным названием")
def test_yg_ui_02_create_project_valid_title(created_project: Page, unique_title: str) -> None:
    """YG-UI-02: Создание проекта с валидным названием."""
    page = created_project

    # Проверки ожидаемого результата кейса:
    # 1) название проекта видно на странице (заголовок проекта);
    # 2) проект появился в списке проектов в сайдбаре.
    with allure.step("Проверка: проект отображается в списке проектов (сайдбар)"):
        sidebar_entry = page.get_by_text(unique_title).first
        try:
            expect(sidebar_entry).to_be_visible()
        except PlaywrightTimeoutError:
            _debug(page, "Проект не найден в сайдбаре; снимок страницы")
            raise AssertionError(f"Проект «{unique_title}» не виден в списке — снимок: {DEBUG_SHOT}")
