"""HTTP-клиент YouGile: сессия requests с авторизацией и базовым URL."""
import requests


class ApiClient(requests.Session):
    """Сессия API YouGile.

    От обычного requests.Session отличается объявленным атрибутом
    base_url, который conftest присваивает при создании фикстуры session.
    Благодаря явному объявлению mypy видит атрибут без type: ignore.
    """

    base_url: str
