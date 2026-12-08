# Дипломная работа: автотесты YouGile

Автоматизированные тесты веб-приложения [YouGile](https://ru.yougile.com) — системы управления задачами и проектами.

## Состав проекта

Проект включает два набора тестов:

- **API-тесты** — проверка REST API YouGile: создание, изменение и удаление проектов, досок и колонок, проверка валидации полей и статус-кодов.
- **UI-тесты** — проверка интерфейса через браузер Chrome (Playwright): авторизация, создание проекта, доски, колонки, выход из аккаунта.

## Технологии

- Python 3.12+
- pytest — запуск тестов
- requests — работа с REST API
- playwright — UI-тесты (браузер Chrome)
- allure-pytest — генерация отчётов Allure

## Структура проекта

```
Автотесты/
├── helpers/                      # вспомогательные модули
│   ├── __init__.py
│   ├── api_client.py             # клиент API (сессия, авторизация, базовые запросы)
│   ├── flatten_projects.py       # работа со списком проектов API
│   └── ui.py                     # общие функции для UI-тестов (клики, отладка, скриншоты)
├── tests/                        # все тесты
│   ├── API/                      # API-тесты
│   │   ├── test_yg_api_01.py     # API: проекты — создание
│   │   ├── test_yg_api_02.py     # API: проекты — изменение
│   │   ├── test_yg_api_03.py     # API: проекты — получение списка
│   │   ├── test_yg_api_04.py     # API: доски
│   │   └── test_yg_api_05.py     # API: колонки
│   └── UI/                       # UI-тесты
│       ├── test_yg_ui_01.py      # UI: авторизация
│       ├── test_yg_ui_02.py      # UI: создание проекта
│       ├── test_yg_ui_03.py      # UI: создание доски
│       ├── test_yg_ui_04.py      # UI: создание колонки
│       └── test_yg_ui_07.py      # UI: выход из аккаунта
├── .env.example                  # учётные данные YouGile, на его основе создаётся файл .env
├── .gitignore
├── conftest.py                   # общие фикстуры pytest (авторизация, создание проектов и т.д.)
└── requirements.txt              # зависимости проекта

```

Папки `.venv`, `__pycache__`, `.pytest_cache`, `allure-results` и `allure-report` создаются автоматически и в репозиторий не входят (см. `.gitignore`).

## Установка

1. Клонировать репозиторий:

   ```
   git clone <URL репозитория>
   cd Автотесты
   ```

2. Создать и активировать виртуальное окружение:

   ```
   python -m venv .venv
   .venv\Scripts\activate          # Windows (cmd и PowerShell)
   source .venv/bin/activate        # Linux/macOS
   ```

3. Установить зависимости:

   ```
   pip install -r requirements.txt
   ```

4. Установить браузер для Playwright:

   ```
   playwright install chrome
   ```

## Переменные окружения

Учётные данные YouGile задаются в файле `.env` в корне проекта. Перед запуском создайте файл .env в корне проекта на основе .env.example и укажите данные учётной записи YouGile:

```
YOUGILE_EMAIL=<ваш email>
YOUGILE_PASSWORD=<ваш пароль>
```

Файл `.env` включён в `.gitignore` и не публикуется в репозиторий. При необходимости те же переменные можно задать вручную в терминале:

```
set YOUGILE_EMAIL=<ваш email>          # Windows (cmd)
set YOUGILE_PASSWORD=<ваш пароль>

$env:YOUGILE_EMAIL="<ваш email>"       # PowerShell
$env:YOUGILE_PASSWORD="<ваш пароль>"

export YOUGILE_EMAIL=<ваш email>       # Linux/macOS
export YOUGILE_PASSWORD=<ваш пароль>
```

## Запуск тестов

Команды выполняются из корня папки `Автотесты`.

Только API-тесты:

```
pytest tests -k api -v
```

Только UI-тесты:

```
pytest tests -k ui -v
```

Вся коллекция:

```
pytest tests -v 
```

## Отчёты Allure

Запуск с сохранением результатов и открытие отчёта:

```
pytest --alluredir=allure-results tests -v
allure serve allure-results
```

Сохранить отчёт статикой (например, для приложения к дипломной работе):

```
allure generate allure-results -o allure-report --clean
allure open allure-report
```

> Отчёт открывается через локальный сервер (`allure serve` или `allure open`).
> Прямое открытие `allure-report/index.html` из файловой системы не работает —
> браузер блокирует загрузку данных (ошибка «500. Не удалось получить данные»).

В отчёте Allure тесты сгруппированы по фичам: `API: проекты`, `API: доски`, `API: колонки`, `UI: авторизация`, `UI: проекты`, `UI: доски`, `UI: колонки`. API-тесты параметризованы по типу названия (латиница, кириллица, префикс с датой) и отображаются с суффиксами `[LAT]`, `[CYR]`, `[QA-...]`.

## Примечания

- API-тесты создают и удаляют тестовые данные через API, оставляя систему в исходном состоянии.
- UI-тесты создают проекты и колонки с уникальными названиями (штамп времени), чтобы повторные прогоны не конфликтовали.
