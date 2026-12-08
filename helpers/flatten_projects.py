from typing import Any, Dict, List


def flatten_projects(raw: Any) -> List[Dict[str, Any]]:
    """
    Превращает ответ GET /projects в плоский список проектов.

    YouGile может вернуть как список, так и объект с пагинацией:
    {"paging": {...}, "content": [...]}. Оба варианта обрабатываем.
    """
    raw_list: List[Any]
    if isinstance(raw, dict):
        raw_list = raw.get("content", [])
    else:
        raw_list = raw

    flat_list: List[Dict[str, Any]] = []
    for project in raw_list:
        if not isinstance(project, dict):
            continue
        flat_list.append(
            {
                "id": project.get("id"),
                "title": project.get("title") or project.get("name"),
            }
        )
    return flat_list
