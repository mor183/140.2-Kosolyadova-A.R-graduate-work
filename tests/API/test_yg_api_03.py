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
def test_yg_api_03_create_board_positive(
    session: ApiClient,
    project_title: str,
    project: dict[str, Any]
) -> None:
    """YG-API-03: Создание доски с валидными данными POST (позитивный кейс)."""

    allure.dynamic.feature("API: доски")
    allure.dynamic.story("Позитивные сценарии")
    allure.dynamic.title(f"YG-API-03: создание доски [{project_title}]")

    project_id: str = project["id"]
    board_title: str = f"Тестовая доска API {project_title}"

    # 1. Отправляем POST /boards с телом из атрибутов тест-кейса
    with allure.step(f"Отправка POST /boards с названием «{board_title}»"):
        payload = {
            "title": board_title,
            "projectId": project_id,
        }
        resp = session.post(f"{session.base_url}/boards", json=payload)

    # 2. Проверяем статус-код (ожидается 201 Created)
    with allure.step("Проверка статус-кода ответа (201)"):
        assert resp.status_code == 201, \
            f"Ожидался статус 201, получен {resp.status_code}: {resp.text}"

    # 3. Проверяем, что в ответе есть непустой id и сохраняем его
    with allure.step("Проверка наличия непустого ID доски в ответе"):
        body = resp.json()
        assert isinstance(body, dict), f"Ожидался JSON-объект, получено: {type(body).__name__}"
        board_id = body.get("id")
        assert isinstance(board_id, str) and len(board_id) > 0, \
            f"В ответе отсутствует непустой id доски: {body}"

    try:
        # 4. Проверяем состав доски через GET /boards/{id}
        #    (POST-ответ содержит только id — это ожидаемое поведение API)
        with allure.step(f"Получение доски через GET /boards/{board_id}"):
            get_resp = session.get(f"{session.base_url}/boards/{board_id}")
            assert get_resp.status_code == 200, \
                f"GET /boards/{board_id} вернул {get_resp.status_code}: {get_resp.text}"
            board = get_resp.json()

        # 5. Доска принадлежит указанному проекту
        with allure.step("Проверка принадлежности доски проекту"):
            assert board.get("projectId") == project_id, \
                f"Доска должна принадлежать проекту {project_id}, получено: {board.get('projectId')}"

        # 6. Название доски совпадает с отправленным
        with allure.step("Проверка названия доски"):
            assert board.get("title") == board_title, \
                f"Название не совпадает: ожидалось '{board_title}', получено '{board.get('title')}'"

        # 7. Доска видна в списке досок проекта (аналог «видна в UI»)
        with allure.step("Проверка видимости доски в списке досок проекта"):
            list_resp = session.get(
                f"{session.base_url}/boards",
                params={"projectId": project_id, "limit": 1000},
            )
            assert list_resp.status_code == 200, \
                f"GET /boards вернул {list_resp.status_code}: {list_resp.text}"
            raw_list = list_resp.json()
            content = raw_list.get("content", []) if isinstance(raw_list, dict) else raw_list
            board_ids = [b.get("id") for b in content if isinstance(b, dict)]
            assert board_id in board_ids, \
                f"Созданная доска {board_id} не найдена в списке досок проекта"
    finally:
        # Постусловие: в YouGile у досок нет DELETE — удаление выполняется
        # как PUT с телом {"deleted": true}
        with allure.step("Постусловие: пометка доски удалённой"):
            del_resp = session.put(
                f"{session.base_url}/boards/{board_id}",
                json={"deleted": True},
            )
            print(f"[Cleanup] Доска {board_id} помечена удалённой (статус {del_resp.status_code})")
