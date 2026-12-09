"""HTTP-клиент YouGile: сессия requests с авторизацией и базовым URL."""
import requests


class ApiClient(requests.Session):
    """Сессия API YouGile.

    От обычного requests.Session отличается объявленным атрибутом
    base_url, который conftest присваивает при создании фикстуры session.
    """

    base_url: str

def delete_project(client: ApiClient, project_id: str) -> None:
    """Удаляет проект. У YouGile нет DELETE для проектов — удаление это PUT {"deleted": true}."""
    resp = client.put(f"{client.base_url}/projects/{project_id}", json={"deleted": True})
    assert resp.status_code in (200, 201), (
        f"Не удалось удалить проект {project_id}: {resp.status_code} {resp.text}"
    )
