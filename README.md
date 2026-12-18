# База знаний (учебный проект)

Сервис для хранения пространств и страниц базы знаний (аналог Confluence / Notion) на Python 3.12 + FastAPI, PostgreSQL, Apache Kafka, ClickHouse и Apache Airflow.

## Структура репозитория

- [KAFKA.md](KAFKA.md) — как проверить отправку событий при создании, просмотре и публикации страницы;

- `Dockerfile`, `docker-compose.yml` — сборка и запуск сервисов;
- `docker/postgres/init.sql` — создание тестовой БД `kb_test` при первом старте Postgres;
- `docker/clickhouse/init.sql` — инициализация БД `kb` в ClickHouse;
- `docker/entrypoint.sh` — автоматический прогон миграций `alembic upgrade head` перед стартом `uvicorn`;
- `dags/` — папка для DAG-файлов Apache Airflow;
- `.github/workflows/ci.yml` — CI-пайплайн (тесты на `pytest` + сборка Docker-образа);
- `.env.example` — шаблон переменных окружения.

## Требования

- Docker и Docker Compose;
- Python 3.12 (если нужно запускать приложение или тесты локально без Docker).

## Быстрый старт

1. Скопируйте файл с переменными окружения:

```bash
cp .env.example .env
```

2. Поднимите основные сервисы (Postgres, Kafka KRaft, ClickHouse, FastAPI):

```bash
docker compose up --build
```

Если нужно поднять ещё и Airflow (требует больше оперативной памяти):

```bash
docker compose --profile airflow up --build
```

## Адреса сервисов

- Веб-интерфейс (статика): `http://localhost:8000/`
- Swagger UI (документация API): `http://localhost:8000/docs`
- ClickHouse HTTP: `http://localhost:8123`
- Airflow UI (при запуске с `--profile airflow`): `http://localhost:8080`
- PostgreSQL: `localhost:5432` (базы `kb` и `kb_test`, логин/пароль `kb` / `kb`)
- Kafka: внутри Docker `kafka:9092`, с хоста `localhost:29092`

## Переменные окружения

Основные переменные описаны в `.env.example`:

- `DATABASE_URL` — строка подключения FastAPI к основной БД (в Docker: `postgresql+psycopg://kb:kb@postgres:5432/kb`);
- `TEST_DATABASE_URL` — строка подключения для `pytest` (`postgresql+psycopg://kb:kb@localhost:5432/kb_test`);
- `KAFKA_BOOTSTRAP_SERVERS` — адрес брокера (`kafka:9092` внутри Docker);
- `KAFKA_TOPIC` — топик событий (`knowledge_events`, создаётся контейнером `kafka-init`);
- `KAFKA_ENABLED` — включение отправки событий (`true` в работе, `false` в тестах/CI);
- `CLICKHOUSE_HOST`, `CLICKHOUSE_PORT`, `CLICKHOUSE_USER`, `CLICKHOUSE_PASSWORD`, `CLICKHOUSE_DB` — параметры ClickHouse;
- `AIRFLOW_CONN_POSTGRES_KB`, `AIRFLOW_CONN_CLICKHOUSE_KB` — подключения для Airflow DAG.

## Запуск тестов локально

Убедитесь, что Postgres запущен (например, `docker compose up -d postgres`), затем:

```bash
pip install -r requirements.txt
pytest
```

По умолчанию `tests/conftest.py` использует `TEST_DATABASE_URL` и отключает Kafka (`KAFKA_ENABLED=false`).

## Что ещё в работе

- Добавить сервис `kafka-consumer` в `docker-compose.yml` после готовности воркера;
- Добавить DDL таблиц `page_events` и `space_daily_stats` в `docker/clickhouse/init.sql`;
- Положить ETL-скрипт (`etl_knowledge_analytics`) в папку `dags/`.
