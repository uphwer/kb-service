from datetime import UTC
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from confluent_kafka import KafkaException
from pydantic import ValidationError

from app import producer
from app.consumer import parse_event, read_event
from app.events import PageEvent, make_event


def test_created_event():
    page = SimpleNamespace(id=17, space_id=2, author_id=1, status="draft")
    event = make_event(page, "page_created")
    assert event.page_id == 17
    assert event.event_type == "page_created"
    assert event.status == "draft"
    assert event.timestamp.tzinfo == UTC
    assert parse_event(event.model_dump_json().encode()) == event
    with pytest.raises(ValidationError):
        PageEvent.model_validate({**event.model_dump(), "status": "unknown"})


def test_bad_json_does_not_stop_reader(caplog):
    page = SimpleNamespace(id=5, space_id=2, author_id=1, status="published")
    good = make_event(page, "page_viewed")
    reader = Mock()
    messages = []
    for payload in (b"{", b"{}", good.model_dump_json().encode()):
        message = Mock()
        message.error.return_value = None
        message.value.return_value = payload
        messages.append(message)
    reader.poll.side_effect = messages
    assert read_event(reader) == good
    assert caplog.text.count("Пропускаю") == 2


def test_kafka_failure_does_not_interrupt_service(monkeypatch, caplog):
    page = SimpleNamespace(id=17, space_id=2, author_id=1, status="published")
    fake = Mock()
    fake.produce.side_effect = KafkaException("offline")
    monkeypatch.setattr(producer, "producer", fake)

    producer.send_event(page, "page_status_changed")

    fake.produce.assert_called_once()
    assert "отправить событие не получилось" in caplog.text
    payload = fake.produce.call_args.kwargs["value"]
    assert PageEvent.model_validate_json(payload).event_type == "page_status_changed"
