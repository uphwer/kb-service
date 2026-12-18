"""Для показа читаем сообщения, которые пришли с начала этого запуска."""

import logging
import os
import time

from confluent_kafka import Consumer, KafkaException, TopicPartition
from pydantic import ValidationError

from app.events import PageEvent
from app.producer import TOPIC

log = logging.getLogger(__name__)


def parse_event(data: bytes | None) -> PageEvent | None:
    try:
        return PageEvent.model_validate_json(data or b"")
    except ValidationError:
        log.warning("Не удалось разобрать сообщение. Пропускаю его.")
        return None


def connect():
    consumer = Consumer(
        {
            "bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092"),
            "group.id": "mz-demo",
            "enable.auto.commit": False,
            "allow.auto.create.topics": False,
        }
    )
    # В нашем топике один раздел. Запоминаем, где заканчиваются старые записи.
    partition = TopicPartition(TOPIC, 0)
    _, end = consumer.get_watermark_offsets(partition, timeout=10)
    consumer.assign([TopicPartition(TOPIC, 0, end)])
    return consumer


def read_event(consumer, timeout=6):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        message = consumer.poll(0.2)
        if message is None:
            continue
        if message.error():
            raise KafkaException(message.error())
        event = parse_event(message.value())
        if event is not None:
            return event
    return None
