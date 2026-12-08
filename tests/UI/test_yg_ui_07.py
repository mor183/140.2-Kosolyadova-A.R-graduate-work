"""YG-UI-07: Выход из аккаунта."""
import allure
from playwright.sync_api import Locator, Page, TimeoutError as PlaywrightTimeoutError, expect


def open_user_menu(page: Page) -> None:
    """Открывает меню пользователя, перебирая варианты кнопки-аватара."""
    candidates: list[Locator] = [
        page.get_by_test_id("workspace-menu-btn"),          # если test id всё же есть
        page.get_by_text("Ан", exact=True).first,           # аватар с инициалами «Ан»
        page.locator("[class*='avatar']").first,            # элемент с avatar в классе
        page.locator("header [role='button']").first,       # кнопка в шапке
    ]
    for locator in candidates:
        try:
            locator.click(timeout=3000)
            return
        except PlaywrightTimeoutError:
            continue

    # Ни один вариант не сработал — сохраняем снимок экрана и падаем с понятной ошибкой
    page.screenshot(path="ui07_debug.png", full_page=True)
    raise AssertionError(
        "Кнопка меню пользователя не найдена (см. ui07_debug.png, "
        "там видно состояние страницы на момент ошибки)"
    )


@allure.feature("UI: авторизация")
@allure.story("Сценарии сессии")
@allure.title("YG-UI-07: выход из аккаунта")
def test_yg_ui_07_logout(logged_in_page: Page) -> None:
    """YG-UI-07: Выход из аккаунта."""
    page = logged_in_page
    page.set_default_timeout(8000)

    # 1. Открываем меню пользователя
    with allure.step("Открытие меню пользователя"):
        open_user_menu(page)

    # 2. Нажимаем «Выход из аккаунта» (если пункта нет — тоже снимок экрана)
    with allure.step("Нажатие пункта «Выход из аккаунта»"):
        logout_item = page.get_by_text("Выход из аккаунта")
        try:
            logout_item.first.click(timeout=3000)
        except PlaywrightTimeoutError:
            page.screenshot(path="ui07_debug.png", full_page=True)
            raise AssertionError("Пункт «Выход из аккаунта» не найден в меню (см. ui07_debug.png)")

    # 3. Проверяем, что мы вернулись на страницу входа
    with allure.step("Проверка: после выхода открылась страница входа"):
        expect(page.get_by_text("Войти").first).to_be_visible()

