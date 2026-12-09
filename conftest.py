import os
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
import requests
from playwright.sync_api import (
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    expect,
    sync_playwright,
)
from dotenv import load_dotenv

import helpers.ui as H
from helpers.api_client import ApiClient, delete_project
from helpers.ui import ID_ERROR_TEXT

load_dotenv(Path(__file__).resolve().parent / ".env")

BASE_URL = "https://ru.yougile.com/api-v2"

# ---------- Общие API-фикстуры ----------

@pytest.fixture(scope="session")
def session() -> Iterator[ApiClient]:
    """API-сессия YouGile с заголовком Authorization: Bearer и атрибутом base_url."""
    api_key = os.getenv("YOUGILE_API_KEY")

    if not api_key:
        email = os.getenv("YOUGILE_EMAIL")
        password = os.getenv("YOUGILE_PASSWORD")
        assert email and password, \
            "Не заданы YOUGILE_API_KEY либо YOUGILE_EMAIL/YOUGILE_PASSWORD в .env"

        # Получаем список компаний
        resp = requests.post(
            f"{BASE_URL}/auth/companies",
            json={"login": email, "password": password},
            timeout=30,
        )
        assert resp.status_code in (200, 201), \
            f"Не удалось получить список компаний: {resp.status_code} {resp.text}"
        companies = resp.json()
        items = companies.get("content", companies) if isinstance(companies, dict) else companies
        assert items, "Список компаний пуст"
        company_id = items[0]["id"]

        # Выпускаем API-ключ
        resp = requests.post(
            f"{BASE_URL}/auth/keys",
            json={"login": email, "password": password, "companyId": company_id},
            timeout=30,
        )
        assert resp.status_code in (200, 201), \
            f"Не удалось выпустить API-ключ: {resp.status_code} {resp.text}"
        api_key = resp.json()["key"]

    s = ApiClient()
    s.headers.update({
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    })
    s.base_url = BASE_URL
    yield s

def delete_project(session: ApiClient, project_id: str) -> None:
    """Удаляет проект. У YouGile нет DELETE — удаление это PUT с {"deleted": true}."""
    resp = session.put(f"{BASE_URL}/projects/{project_id}", json={"deleted": True})
    assert resp.status_code in (200, 201), (
        f"Не удалось удалить проект {project_id}: {resp.status_code} {resp.text}"
    )

# ---------- Фикстуры проектов (API) ----------

@pytest.fixture
def project_title(request: pytest.FixtureRequest) -> str:
    """Название проекта, переданное тесту через parametrize (indirect)."""
    return request.param

@pytest.fixture
def project(session: ApiClient, project_title: str) -> Iterator[dict[str, Any]]:
    """Создаёт проект с названием project_title, отдаёт ответ API и удаляет проект после теста."""
    resp = session.post(f"{BASE_URL}/projects", json={"title": project_title})
    assert resp.status_code in (200, 201), \
        f"Не удалось создать проект: {resp.status_code} {resp.text}"
    project_data = resp.json()
    project_id = project_data["id"]

    yield project_data

    delete_project(session, project_id)

# ---------- UI-фикстуры ----------

@pytest.fixture
def ui_page() -> Iterator[Page]:
    """Открывает Chrome и главную страницу YouGile."""
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.goto("https://ru.yougile.com")
        yield page
        browser.close()

def login(page: Page) -> None:
    """Предусловие: вход в YouGile с валидными данными."""
    email = os.getenv("YOUGILE_EMAIL")
    password = os.getenv("YOUGILE_PASSWORD")
    assert email, "Предусловие: не задан YOUGILE_EMAIL в переменных окружения"
    assert password, "Предусловие: не задан YOUGILE_PASSWORD в переменных окружения"

    page.goto("https://ru.yougile.com/team/")
    email_input = page.locator('[autocomplete="email"]')
    expect(email_input).to_be_visible(timeout=20000), "Поле «Email» не появилось"
    email_input.fill(email)

    password_input = page.locator('[autocomplete="current-password"]')
    expect(password_input).to_be_visible(timeout=10000), "Поле «Пароль» не появилось"
    password_input.fill(password)

    login_button = page.locator(".bg-action-default[role='button']")
    expect(login_button).to_be_visible(timeout=10000), "Кнопка «Войти» не найдена"
    login_button.click()

    expect(page.get_by_text("Мои задачи").first).to_be_visible(timeout=20000), \
        "Рабочая область не загрузилась — авторизация не выполнена"

@pytest.fixture
def logged_in_page() -> Iterator[Page]:
    """Браузер Chrome с выполненным входом."""
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        login(page)
        yield page
        browser.close()

# ---------- Общий флоу создания проекта через UI ----------

@pytest.fixture
def project_cleaner(session: ApiClient) -> Iterator[list[str]]:
    """Удаляет после теста все проекты, которых не было до него.
    Доски и колонки уходят вместе с проектом."""
    before: set[str] = {p["id"] for p in H.list_projects(session)}
    created: list[str] = []
    yield created
    for item in H.list_projects(session):
        if item.get("id") not in before:
         delete_project(session, item["id"])

@pytest.fixture
def create_project(
    logged_in_page: Page,
    project_cleaner: list[str],
) -> Callable[[str], Page]:
    """Фабрика: создаёт проект с заданным названием через UI и возвращает открытую
    страницу проекта. Внутри — проверка ожидаемого результата YG-UI-02 (название видно)."""

    def _create(new_title: str) -> Page:
        page = logged_in_page
        page.set_default_timeout(8000)
        shot = "project_setup"

        # 1. Открываем рабочую область
        page.goto("https://ru.yougile.com/team/")

        # 2. «Добавить проект» → ждём меню шаблонов → «Проект с задачами».
        #    Меню иногда не открывается с первого клика — ретраим до 3 раз
        template_opened = False
        for _attempt in range(3):
            H.click_first_visible(
                page,
                [
                    page.get_by_text("Добавить проект").first,
                    page.get_by_text("Добавить проект").first.locator("xpath=.."),
                    page.get_by_role("button", name="Добавить проект"),
                ],
                "Кнопка «Добавить проект»",
                shot,
            )
            try:
                page.get_by_text("Проект с задачами").first.click(timeout=5000)
                template_opened = True
                break
            except PlaywrightTimeoutError:
                page.wait_for_timeout(1000)
        if not template_opened:
            H.debug(page, "Меню шаблонов не открылось; снимок страницы", shot)
            raise AssertionError(
                f"Шаблон «Проект с задачами» не найден — снимок: {H.shot_path(shot)}"
            )
        page.wait_for_timeout(1500)

        # 3. Название проекта (плейсхолдер «Введите название проекта…»)
        title_candidates = [
            page.get_by_placeholder("Введите название проекта…").first,
            page.get_by_placeholder(r"[Нн]азвание проекта", exact=False),
            page.locator("[role='dialog'] input").first,
        ]
        title_input: Locator | None = None
        for input_locator in title_candidates:
            try:
                input_locator.click(timeout=2500)
                input_locator.fill(new_title, timeout=2500)
                title_input = input_locator
                break
            except PlaywrightTimeoutError:
                continue
        if title_input is None:
            H.debug(page, "Поле названия проекта не найдено; снимок страницы", shot)
            raise AssertionError(
                f"Поле названия проекта не найдено — снимок: {H.shot_path(shot)}"
            )

        # 4. Уникальный ID-префикс: короткий случайный (поле режет длинные значения),
        #    до 3 попыток; запасной ход — Tab из поля названия
        prefix_locator = (
            page.get_by_text("ID-префикс проекта").locator("xpath=following::input").nth(1)
        )
        prefix_ok = False
        for _attempt in range(3):
            prefix = H.generate_prefix()
            filled = False
            try:
                prefix_locator.click(timeout=2000)
                prefix_locator.fill(prefix, timeout=2000)
                filled = True
            except PlaywrightTimeoutError:
                try:
                    title_input.click(timeout=2000)
                    page.keyboard.press("Tab")
                    page.wait_for_timeout(300)
                    page.keyboard.press("Control+A")
                    page.keyboard.type(prefix)
                    filled = True
                except PlaywrightTimeoutError:
                    pass
            if not filled:
                continue

            # Ждём исчезновения ошибки «Проект с таким ID уже существует» (до 5 секунд)
            gone = True
            for _ in range(5):
                if page.get_by_text(ID_ERROR_TEXT).count() == 0:
                    break
                gone = False
                page.wait_for_timeout(1000)
            if gone:
                prefix_ok = True
                break
            # Ошибка осталась — префикс занят, пробуем другой
        if not prefix_ok:
            H.debug(page, "Не удалось подобрать уникальный ID-префикс; снимок страницы", shot)
            raise AssertionError(
                f"Не удалось подобрать уникальный ID-префикс — снимок: {H.shot_path(shot)}"
            )

        # 5. Подтверждаем создание кнопкой формы
        H.click_first_visible(
            page,
            [
                page.get_by_role("button", name="Добавить проект с задачами"),
                page.get_by_role("button", name="Добавить"),
            ],
            "Кнопка «Добавить проект с задачами»",
            shot,
        )
        page.wait_for_timeout(2000)

        # 6. Ожидаемый результат: проект создан и открыт (название видно)
        try:
            expect(page.get_by_text(new_title).first).to_be_visible(timeout=10000)
        except PlaywrightTimeoutError:
            H.debug(page, "Проект не создан или не открыт; снимок страницы", shot)
            raise AssertionError(
                f"Проект «{new_title}» не создан — снимок: {H.shot_path(shot)}"
            )
        return page

    return _create
