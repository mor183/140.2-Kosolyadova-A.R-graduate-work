"""YG-UI-03: Создание доски внутри проекта."""
import time
from collections.abc import Callable

import allure
import pytest
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect

import helpers.ui as H


@pytest.fixture
def unique_board_title() -> str:
    """Уникальное название доски, чтобы повторные прогоны не конфликтовали."""
    return f"UI-03-доска-{time.strftime('%Y%m%d-%H%M%S')}"


@allure.feature("UI: доски")
@allure.story("Позитивные сценарии")
@allure.title("YG-UI-03: создание доски внутри проекта")
def test_yg_ui_03_create_board(
    create_project: Callable[[str], Page],
    unique_board_title: str,
) -> None:
    """Создание доски внутри проекта: доска создана и отображается."""

    with allure.step("Предусловие: создание проекта через UI"):
        project_title: str = H.unique_title("UI-03-проект")
        page: Page = create_project(project_title)
        board_header = page.get_by_text("Новая доска").first

    def _menu_visible() -> bool:
        return (
            page.get_by_text("Создать доску").count() > 0
            or page.get_by_text("Добавить доску").count() > 0
            or page.get_by_text("Переименовать").count() > 0
        )

    def _open_add_menu() -> bool:
        """Открывает меню добавления доски. Иконки «⋮» и «+» — картинки без ролей,
        поэтому сначала кликаем по координатам правее заголовка, потом локаторами."""
        try:
            box = board_header.bounding_box(timeout=3000)
        except Exception:
            box = None
        if box:
            cy = box["y"] + box["height"] / 2
            # ~+30px — «⋮», ~+65px — «+» (расстояния со скриншота доски)
            for dx in (30, 65, 45, 85):
                page.mouse.click(box["x"] + box["width"] + dx, cy)
                page.wait_for_timeout(800)
                if _menu_visible():
                    return True
                if page.get_by_text("Создать колонку").count() > 0:
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(400)
        try:
            H.click_first_visible(
                page,
                [
                    board_header.locator("xpath=following-sibling::*[1]"),
                    board_header.locator("xpath=following-sibling::*[2]"),
                    board_header.locator("xpath=.."),
                ],
                "Область заголовка «Новая доска»",
                "ui03_debug",
            )
            page.wait_for_timeout(800)
            return _menu_visible()
        except AssertionError:
            return False

    with allure.step("Открытие меню добавления доски (с ретраями)"):
        created = False
        for _attempt in range(3):
            if _open_add_menu():
                clicked_item = False
                for locator in [
                    page.get_by_text("Создать доску").first,
                    page.get_by_text("Добавить доску").first,
                    page.get_by_role("button", name="Создать доску"),
                    page.get_by_role("button", name="Добавить доску"),
                ]:
                    if locator.count() > 0:
                        try:
                            locator.click(timeout=2000)
                            clicked_item = True
                            break
                        except PlaywrightTimeoutError:
                            continue
                page.wait_for_timeout(1500)
                if clicked_item:
                    created = True
                    break
                page.keyboard.press("Escape")
                page.wait_for_timeout(500)
            else:
                page.wait_for_timeout(1000)

    # Задаём название доски: поле ввода либо переименование дефолтной
    with allure.step(f"Задание названия доски «{unique_board_title}»"):
        title_candidates = [
            page.get_by_placeholder("Название").first,
            page.get_by_placeholder("Имя доски").first,
            page.get_by_placeholder("Название доски").first,
            page.locator("[role='dialog'] input").first,
        ]
        filled = False
        for input_locator in title_candidates:
            try:
                input_locator.click(timeout=2000)
                input_locator.fill(unique_board_title, timeout=2000)
                filled = True
                break
            except PlaywrightTimeoutError:
                continue
        if not filled:
            try:
                page.get_by_text("Новая доска").first.dblclick(timeout=3000)
                page.wait_for_timeout(500)
                page.keyboard.press("Control+A")
                page.keyboard.type(unique_board_title)
                page.keyboard.press("Enter")
                filled = True
            except PlaywrightTimeoutError:
                pass
        if not filled:
            H.debug(page, "Поле названия доски не найдено; снимок страницы", "ui03_debug")
            raise AssertionError(
                f"Не удалось задать название доски — снимок: {H.shot_path('ui03_debug')}"
            )

    # Ожидаемый результат: название новой доски видно на странице
    with allure.step("Проверка: название новой доски видно на странице"):
        try:
            expect(page.get_by_text(unique_board_title).first).to_be_visible(timeout=10000)
        except PlaywrightTimeoutError:
            H.debug(page, "Доска не создана или не отображается; снимок страницы", "ui03_debug")
            raise AssertionError(
                f"Доска «{unique_board_title}» не создана — снимок: {H.shot_path('ui03_debug')}"
            )
