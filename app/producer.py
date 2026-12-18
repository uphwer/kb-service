"""Один отправитель на всё приложение."""

import logging
import os
from contextlib import asynccontextmanager
from threading import Event, Thread

from confluent_kafka import KafkaException, Producer

from app.events import Action, Page, make_event

log = logging.getLogger(__name__)
TOPIC = os.getenv("KAFKA_TOPIC", "knowledge_events")
producer = None


def delivery_report(error, message):
    if error:
        log.error("Не удалось доставить сообщение в Kafka: %s", error)


def send_event(page: Page, action: Action):
    if producer is None:
        return
    event = make_event(page, action)
    try:
        producer.produce(
            TOPIC,
            key=str(page.id),
            value=event.model_dump_json(),
            on_delivery=delivery_report,
        )
    except (KafkaException, BufferError):
        log.exception("Страница доступна, но отправить событие не получилось")


@asynccontextmanager
async def lifespan(app):
    global producer
    if os.getenv("KAFKA_ENABLED", "false").lower() != "true":
        yield
        return

    try:
        producer = Producer(
            {
                "bootstrap.servers": os.getenv(
                    "KAFKA_BOOTSTRAP_SERVERS", "localhost:29092"
                ),
                "message.timeout.ms": 4000,
                "allow.auto.create.topics": False,
            }
        )
    except KafkaException:
        log.exception("Не удалось настроить Kafka. Продолжаем без отправки событий.")
        yield
        return

    # Ответ от Kafka может прийти уже после того, как человек открыл страницу.
    stop = Event()

    def check_delivery():
        while not stop.is_set():
            producer.poll(0.2)

    thread = Thread(target=check_delivery, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()
        producer.flush(5)
        producer = None
