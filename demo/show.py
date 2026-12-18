"""Сценарий показа. Запросы идут в приложение М, ответы читаем отдельно из Kafka."""

import os
from contextlib import closing
from uuid import uuid4

import httpx

from app.consumer import connect, read_event
from app.producer import TOPIC


def check_message(reader, response, action):
    response.raise_for_status()
    page = response.json()
    print(
        f"Ответ приложения — {response.status_code}. Страница №{page['id']}, статус {page['status']}."
    )
    event = read_event(reader)
    if event is None:
        raise RuntimeError(
            "Приложение ответило, но за 6 секунд сообщение из Kafka не пришло."
        )
    print("Сообщение из Kafka")
    print(event.model_dump_json(indent=2))
    if (
        event.event_type != action
        or event.page_id != page["id"]
        or event.status != page["status"]
        or event.author_id != page["author_id"]
        or event.space_id != page["space_id"]
    ):
        raise RuntimeError("Данные в сообщении не совпали с ответом приложения.")
    return page["id"]


def show(url):
    with (
        httpx.Client(base_url=url, trust_env=False, timeout=8) as site,
        closing(connect()) as reader,
    ):
        user = site.get("/users").raise_for_status().json()[0]
        space = (
            site.post(
                "/spaces",
                json={
                    "name": "Учёба " + uuid4().hex[:8],
                    "owner_id": user["id"],
                },
            )
            .raise_for_status()
            .json()
        )
        print(
            f"\nБаза знаний  •  Автор — {user['username']}  •  Топик — {TOPIC}"
        )
        input("\n1. Создать страницу «Расписание»? Нажми Enter. ")
        response = site.post(
            "/pages",
            json={
                "title": "Расписание",
                "space_id": space["id"],
                "author_id": user["id"],
            },
        )
        page_id = check_message(reader, response, "page_created")
        path = f"/pages/{page_id}"

        input("\n2. Нажми Enter, чтобы открыть страницу. ")
        check_message(reader, site.get(path), "page_viewed")

        input("\n3. Нажми Enter, чтобы опубликовать черновик. ")
        status = {"status": "published"}
        check_message(
            reader, site.patch(path + "/status", json=status), "page_status_changed"
        )

        input("\n4. Что будет, если опубликовать её ещё раз? Нажми Enter. ")
        response = site.patch(path + "/status", json=status)
        if response.status_code != 400:
            raise RuntimeError("Ожидался отказ при повторной публикации.")
        print("Ответ приложения — 400. Страница уже опубликована.")
        if read_event(reader, timeout=1.2) is not None:
            raise RuntimeError("В Kafka пришло лишнее сообщение.")
        print("Статус не изменился. Нового сообщения в Kafka нет.")
        print("\nИтого за этот показ — 4 запроса к странице и 3 события.")


if __name__ == "__main__":
    show(os.getenv("API_URL", "http://127.0.0.1:8000"))
