import allure
import pytest

from typing import Any

from helpers.api_client import ApiClient


@pytest.mark.parametrize(
    "project_title",
    ["LAT", "CYR", "QA-2026"],
    indirect=True,
    ids=["латиница", "кириллица", "префикс-дата"]
)
def test_yg_api_02_get_project_by_id_positive(
    session: ApiClient,
    project_title: str,
    project: dict[str, Any]
) -> None:
    """YG-API-02: Получение проекта по ID с валидными данными (позитивный кейс)."""

    allure.dynamic.feature("API: проекты")
    allure.dynamic.story("Позитивные сценарии")
    allure.dynamic.title(f"YG-API-02: получение проекта по ID [{project_title}]")

    project_id: str = project["id"]

    # 1. Отправляем GET /projects/{id}
    with allure.step("Отправка GET /projects/{id}"):
        resp = session.get(f"{session.base_url}/projects/{project_id}")

    # 2. Проверяем статус-код
    with allure.step("Проверка статус-кода ответа"):
        assert resp.status_code == 200, \
            f"Ожидался статус 200, получен {resp.status_code}: {resp.text}"

    # 3. Проверяем тело ответа
    with allure.step("Проверка тела ответа: тип и ID"):
        body = resp.json()
        assert isinstance(body, dict), f"Ожидался JSON-объект, получено: {type(body).__name__}"
        assert body.get("id") == project_id, \
            f"ID в ответе не совпадает: ожидался {project_id}, получен {body.get('id')}"

    # 4. Проверяем, что название совпадает с тем, с которым создавали проект
    with allure.step("Проверка названия проекта"):
        found_title = body.get("title") or body.get("name")
        assert found_title is not None, "В ответе нет названия проекта (title/name)"
        assert found_title.startswith(project_title), \
            f"Название не начинается с '{project_title}': получено '{found_title}'"
