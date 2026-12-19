# kb-service

Учебная база знаний: пространства и страницы. API на FastAPI, данные в PostgreSQL. Kafka принимает события страниц, Airflow считает дневную статистику и пишет её в ClickHouse.

## Быстрый старт

Нужны Docker и Docker Compose.

```bash
cp .env.example .env
docker compose up --build
```

Swagger: http://localhost:8000/docs. Перед запуском API контейнер применяет миграции Alembic.

## Интерфейс и аналитика

Чтобы запустить интерфейс, комментарии, эндпоинты аналитики и Airflow:

```bash
docker compose -f docker-compose.yml -f compose.g.yaml --profile airflow up --build
```

- Интерфейс: http://localhost:8000/
- Дополнительные эндпоинты: http://localhost:8000/g-docs
- Airflow: http://localhost:8080
- ClickHouse HTTP: http://localhost:8123

DAG `etl_knowledge_analytics` читает Postgres и заполняет `space_daily_stats` в ClickHouse. События Kafka туда пока не пишутся. Для проверки Kafka запусти обычный Compose и следуй инструкции в [KAFKA.md](KAFKA.md).

## Тесты

Для локального запуска нужен Python 3.12. Тесты используют `kb_test` и не требуют Kafka.

```bash
docker compose up -d --wait postgres
python -m pip install -r requirements.txt
python -m pytest
```

GitHub Actions прогоняет эти тесты и собирает Docker-образ. Дополнительные проверки API и ETL можно запустить отдельно: `python -m pytest checks`.
