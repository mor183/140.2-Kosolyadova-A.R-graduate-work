"""YG-API-05: Обновление названия проекта через PUT (позитивный кейс)."""
import random
import time

from typing import Any

import allure
import pytest

from helpers.api_client import ApiClient


@pytest.mark.parametrize(
    "project_title",
    ["LAT", "КИР", "QA-2026"],
    indirect=True,
    ids=["латиница", "кириллица", "префикс-дата"]
)
def test_yg_api_05_update_project_positive(
    session: ApiClient,
    project_title: str,
    project: dict[str, Any]
) -> None:
    """YG-API-05: Обновление названия проекта через PUT (позитивный кейс)."""

    allure.dynamic.feature("API: проекты")
    allure.dynamic.story("Позитивные сценарии")
    allure.dynamic.title(
        f"YG-API-05: обновление названия проекта [{project_title}]"
    )

    project_id: str = project["id"]

    # 1. Формируем новое название с уникальным суффиксом.
    #    YouGile дедуплицирует названия проектов в компании: если проект с таким
    #    именем уже существует (например, сирота от прошлого прогона), API молча
    #    добавляет «(2)». Уникальный суффикс исключает коллизию.
    new_title = (
        f"{project_title} (edited) "
        f"{time.strftime('%Y%m%d-%H%M%S')}-{random.randint(100, 999)}"
    )

    # 2. Отправляем PUT /projects/{id} с новым названием
    payload = {"title": new_title}
    resp = session.put(f"{session.base_url}/projects/{project_id}", json=payload)

    # 3. Проверяем статус-код
    assert resp.status_code == 200, \
        f"Ожидался статус 200, получен {resp.status_code}: {resp.text}"

    # 4. Проверяем, что в ответе вернулся объект с нужным ID.
    #    Тело PUT-ответа содержит только id (без title) — название проверяем по GET
    body = resp.json()
    assert isinstance(body, dict), f"Ожидался JSON-объект, получено: {type(body).__name__}"
    assert body.get("id") == project_id, \
        f"ID в ответе не совпадает: ожидался {project_id}, получен {body.get('id')}"

    # 5. Перепроверяем через GET, что изменение реально сохранилось.
    #    Именно здесь ловится дедупликация названий: если API подменил название,
    #    GET вернёт значение с суффиксом
    get_resp = session.get(f"{session.base_url}/projects/{project_id}")
    assert get_resp.status_code == 200, \
        f"GET вернул {get_resp.status_code}: {get_resp.text}"
    get_body = get_resp.json()
    final_title = get_body.get("title") or get_body.get("name")
    assert final_title == new_title, \
        f"После GET название не совпадает: ожидалось '{new_title}', получено '{final_title}'"
