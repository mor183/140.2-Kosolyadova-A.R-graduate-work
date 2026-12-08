import os
import re
from collections.abc import Iterator

import allure
import pytest
from playwright.sync_api import Page, expect, sync_playwright


@pytest.fixture
def ui_page() -> Iterator[Page]:
    """Открывает Chrome и рабочую область YouGile (на ней рендерится форма входа)."""
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.goto("https://ru.yougile.com/team/")
        yield page
        browser.close()


@allure.feature("UI: авторизация")
@allure.story("Позитивные сценарии")
@allure.title("YG-UI-01: вход с валидными данными")
def test_yg_ui_01_login_valid(ui_page: Page) -> None:
    """YG-UI-01: Вход в аккаунт с валидными данными."""

    with allure.step("Предусловие: проверка учетных данных в переменных окружения"):
        email = os.getenv("YOUGILE_EMAIL")
        password = os.getenv("YOUGILE_PASSWORD")
        assert email, "Предусловие: не задан YOUGILE_EMAIL в переменных окружения"
        assert password, "Предусловие: не задан YOUGILE_PASSWORD в переменных окружения"

    # 1. Вводим email в поле «Email» (ищем по атрибуту autocomplete)
    with allure.step("Ввод email в поле «Email»"):
        email_input = ui_page.locator('[autocomplete="email"]')
        expect(email_input).to_be_visible(timeout=20000)
        email_input.fill(email)

    # 2. Вводим пароль в поле «Пароль»
    with allure.step("Ввод пароля в поле «Пароль»"):
        password_input = ui_page.locator('[autocomplete="current-password"]')
        expect(password_input).to_be_visible(timeout=10000)
        password_input.fill(password)

    # 3. Нажимаем кнопку «Войти»
    with allure.step("Нажатие кнопки «Войти»"):
        login_button = ui_page.locator(".bg-action-default[role='button']")
        expect(login_button).to_be_visible(timeout=10000)
        login_button.click()

    # 4. Проверяем, что авторизация выполнена: открылась рабочая область
    #    с проектами, а форма входа исчезла
    with allure.step("Проверка загрузки рабочей области после входа"):
        expect(ui_page.get_by_text(re.compile(r"Мои задачи", re.IGNORECASE)).first) \
            .to_be_visible(timeout=20000)
        "Рабочая область не загрузилась — авторизация не выполнена"
        assert email_input.count() == 0 or not email_input.first.is_visible(), \
            "После входа форма авторизации всё ещё отображается"
        assert "yougile.com" in ui_page.url, \
            f"Неожиданный адрес после входа: {ui_page.url}"
