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
def test_yg_api_04_create_column_positive(
    session: ApiClient,
    project_title: str,
    project: dict[str, Any]
) -> None:
    """YG-API-04: Создание колонки с валидными данными POST (позитивный кейс)."""

    allure.dynamic.feature("API: колонки")
    allure.dynamic.story("Позитивные сценарии")
    allure.dynamic.title(f"YG-API-04: создание колонки [{project_title}]")

    # Предусловие: существует проект (фикстура project) и доска
    with allure.step(f"Предусловие: создание доски «Доска для колонки {project_title}»"):
        project_id: str = project["id"]
        board_title: str = f"Доска для колонки {project_title}"

        board_resp = session.post(
            f"{session.base_url}/boards",
            json={"title": board_title, "projectId": project_id},
        )
        assert board_resp.status_code == 201, \
            f"Предусловие: не удалось создать доску, статус {board_resp.status_code}: {board_resp.text}"
        board_id = board_resp.json().get("id")
        assert isinstance(board_id, str) and len(board_id) > 0, \
            f"Предусловие: в ответе нет id доски: {board_resp.text}"

    column_title: str = "Тестовая колонка API"

    try:
        # 1. Отправляем POST /columns с телом из атрибутов тест-кейса
        with allure.step(f"Отправка POST /columns с названием «{column_title}»"):
            payload = {
                "title": column_title,
                "boardId": board_id,
            }
            resp = session.post(f"{session.base_url}/columns", json=payload)

        # 2. Проверяем статус-код (ожидается 201 Created)
        with allure.step("Проверка статус-кода ответа (201)"):
            assert resp.status_code == 201, \
                f"Ожидался статус 201, получен {resp.status_code}: {resp.text}"

        # 3. Проверяем, что в ответе есть непустой id и сохраняем его
        with allure.step("Проверка наличия непустого ID колонки в ответе"):
            body = resp.json()
            assert isinstance(body, dict), f"Ожидался JSON-объект, получено: {type(body).__name__}"
            column_id = body.get("id")
            assert isinstance(column_id, str) and len(column_id) > 0, \
                f"В ответе отсутствует непустой id колонки: {body}"

        # 4. Проверяем состав колонки через GET /columns/{id}
        #    (POST-ответ содержит только id — как у проектов и досок)
        with allure.step(f"Получение колонки через GET /columns/{column_id}"):
            get_resp = session.get(f"{session.base_url}/columns/{column_id}")
            assert get_resp.status_code == 200, \
                f"GET /columns/{column_id} вернул {get_resp.status_code}: {get_resp.text}"
            column = get_resp.json()

        # 5. Колонка принадлежит указанной доске
        with allure.step("Проверка принадлежности колонки доске"):
            assert column.get("boardId") == board_id, \
                f"Колонка должна принадлежать доске {board_id}, получено: {column.get('boardId')}"

        # 6. Название колонки совпадает с отправленным
        with allure.step("Проверка названия колонки"):
            assert column.get("title") == column_title, \
                f"Название не совпадает: ожидалось '{column_title}', получено '{column.get('title')}'"

        # 7. Колонка видна в списке колонок доски (аналог «отображается на доске»)
        with allure.step("Проверка видимости колонки в списке колонок доски"):
            list_resp = session.get(
                f"{session.base_url}/columns",
                params={"boardId": board_id, "limit": 1000},
            )
            assert list_resp.status_code == 200, \
                f"GET /columns вернул {list_resp.status_code}: {list_resp.text}"
            raw_list = list_resp.json()
            content = raw_list.get("content", []) if isinstance(raw_list, dict) else raw_list
            column_ids = [c.get("id") for c in content if isinstance(c, dict)]
            assert column_id in column_ids, \
                f"Созданная колонка {column_id} не найдена в списке колонок доски"
    finally:
        # Постусловие: DELETE для колонок не поддерживается —
        # удаляем через PUT с телом {"deleted": true}
        with allure.step("Постусловие: пометка колонки удалённой"):
            col_del = session.put(
                f"{session.base_url}/columns/{column_id}",
                json={"deleted": True},
            )
            print(f"[Cleanup] Колонка {column_id} помечена удалённой (статус {col_del.status_code})")

        # Удаляем вспомогательную доску (тоже PUT с deleted: true)
        with allure.step("Постусловие: пометка вспомогательной доски удалённой"):
            board_del = session.put(
                f"{session.base_url}/boards/{board_id}",
                json={"deleted": True},
            )
            print(f"[Cleanup] Доска {board_id} помечена удалённой (статус {board_del.status_code})")
