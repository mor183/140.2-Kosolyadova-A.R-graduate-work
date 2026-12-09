import allure
import pytest

from typing import Any

from helpers.api_client import ApiClient
from helpers.flatten_projects import flatten_projects


@pytest.mark.parametrize(
    "project_title",
    ["LAT", "КИР", "QA-2026"],
    indirect=True,
    ids=["латиница", "кириллица", "префикс-дата"]
)
def test_yg_api_01_create_project_positive(
    session: ApiClient,
    project_title: str,
    project: dict[str, Any]
) -> None:
    """YG-API-01: Создание проекта с валидными данными (позитивный кейс)."""

    allure.dynamic.feature("API: проекты")
    allure.dynamic.story("Позитивные сценарии")
    allure.dynamic.title(f"YG-API-01: создание проекта с валидными данными [{project_title}]")

    # 1. Проверяем, что проект создан и имеет валидный ID
    with allure.step("Проверка валидности ID созданного проекта"):
        project_id: str = project["id"]
        assert isinstance(project_id, str) and len(project_id) > 0, \
            "ID проекта должен быть непустой строкой"

    # 2. Проверяем наличие проекта в общем списке
    with allure.step("Получение списка проектов и поиск созданного по ID"):
        resp = session.get(
            f"{session.base_url}/projects",
            params={"limit": 1000},
        )
        raw_list = resp.json()
        flat_list = flatten_projects(raw_list)
        matching_projects = [p for p in flat_list if p.get("id") == project_id]
        assert len(matching_projects) == 1, \
            f"Ожидался 1 проект c id={project_id}, найдено: {len(matching_projects)}"

    # 3. Проверяем соответствие названия
    with allure.step("Проверка названия проекта в списке"):
        found_title = matching_projects[0].get("title") or matching_projects[0].get("name")
        assert found_title is not None, "Не удалось получить название проекта из списка"
        assert found_title.startswith(project_title), \
            f"Название не начинается с префикса '{project_title}': получено '{found_title}'"
