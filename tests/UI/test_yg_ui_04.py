"""YG-UI-04: Создание колонки на доске проекта."""
import time
from collections.abc import Callable

import allure
import pytest
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect

import helpers.ui as H


@pytest.fixture
def unique_project_title() -> str:
    return f"UI-04-проект-{time.strftime('%Y%m%d-%H%M%S')}"


@pytest.fixture
def project_page(
    create_project: Callable[[str], Page],
    unique_project_title: str,
) -> Page:
    """Предусловие: проект создан через UI и открыт."""
    return create_project(unique_project_title)


@allure.feature("UI: колонки")
@allure.story("Позитивные сценарии")
@allure.title("YG-UI-04: создание колонки на доске проекта")
def test_yg_ui_04_create_column(project_page: Page, unique_project_title: str) -> None:
    """Создание колонки на доске проекта: колонка создана и отображается."""
    page = project_page
    column_name = f"UI-04-колонка-{time.strftime('%Y%m%d-%H%M%S')}"

    # 1. Нажимаем «Создать колонку». Если кнопка недоступна — открываем меню «+»
    #    рядом с заголовком «Новая доска» и пробуем снова
    with allure.step("Нажатие «Создать колонку» (с запасным ходом через «+»)"):
        create_button_candidates = [
            page.get_by_role("button", name="Создать колонку"),
            page.get_by_text("Создать колонку").first,
            page.get_by_text("Создать колонку").first.locator("xpath=.."),
        ]
        try:
            H.click_first_visible(page, create_button_candidates, "Кнопка «Создать колонку»", "ui04_debug")
        except AssertionError:
            H.click_first_visible(
                page,
                [
                    page.get_by_text("Новая доска").first.locator("xpath=following-sibling::*[1]"),
                    page.get_by_text("Новая доска").first.locator("xpath=following-sibling::*[2]"),
                ],
                "Кнопка «+» на доске",
                "ui04_debug",
            )
            page.wait_for_timeout(500)
            H.click_first_visible(
                page,
                create_button_candidates,
                "Кнопка «Создать колонку» (после «+»)",
                "ui04_debug",
            )
        page.wait_for_timeout(1000)

    # 2. Задаём название колонки. Вариант А: поле ввода — заполняем.
    #    Вариант Б: колонка создалась сразу с именем «Новая колонка» — переименовываем
    with allure.step(f"Задание названия колонки «{column_name}»"):
        title_candidates = [
            page.get_by_placeholder("Название").first,
            page.get_by_placeholder("Имя столбца").first,
            page.get_by_placeholder("Название столбца").first,
            page.locator("[role='dialog'] input").first,
        ]
        filled = False
        for input_locator in title_candidates:
            try:
                input_locator.click(timeout=2000)
                input_locator.fill(column_name, timeout=2000)
                filled = True
                break
            except PlaywrightTimeoutError:
                continue
        if not filled:
            try:
                new_column = page.get_by_text("Новая колонка").last
                new_column.dblclick(timeout=3000)
                page.wait_for_timeout(500)
                page.keyboard.press("Control+A")
                page.keyboard.type(column_name)
                page.keyboard.press("Enter")
            except PlaywrightTimeoutError:
                H.debug(page, "Поле названия колонки не найдено; снимок страницы", "ui04_debug")
                raise AssertionError(
                    f"Поле названия колонки не найдено — снимок: {H.shot_path('ui04_debug')}"
                )

    # 3. Ожидаемый результат: название колонки видно на доске
    with allure.step("Проверка: название колонки видно на доске"):
        try:
            expect(page.get_by_text(column_name).first).to_be_visible(timeout=10000)
        except PlaywrightTimeoutError:
            H.debug(page, "Колонка не создана или не отображается; снимок страницы", "ui04_debug")
            raise AssertionError(
                f"Колонка «{column_name}» не создана — снимок: {H.shot_path('ui04_debug')}"
            )
