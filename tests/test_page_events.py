from unittest.mock import Mock
from uuid import uuid4

from app import producer
from app.events import PageEvent


def test_api_sends_only_successful_page_events(client, monkeypatch):
    kafka = Mock()
    monkeypatch.setattr(producer, "producer", kafka)
    user = client.get("/users").json()[0]["id"]
    space = client.post("/spaces", json={"name": str(uuid4()), "owner_id": user}).json()
    data = {"space_id": space["id"], "author_id": user, "title": "Черновик"}
    page = client.post("/pages", json=data).json()
    url = f"/pages/{page['id']}"
    assert client.get(url).status_code == 200
    status = {"status": "published"}
    assert client.patch(f"{url}/status", json=status).status_code == 200
    assert client.patch(f"{url}/status", json=status).status_code == 400
    assert client.get("/pages/999999").status_code == 404
    assert client.get(f"/spaces/{space['id']}/pages").status_code == 200

    events = []
    for call in kafka.produce.call_args_list:
        assert call.args == (producer.TOPIC,)
        assert call.kwargs["key"] == str(page["id"])
        event = PageEvent.model_validate_json(call.kwargs["value"])
        assert event.page_id == page["id"]
        events.append((event.event_type, event.status))
    assert events == [
        ("page_created", "draft"),
        ("page_viewed", "draft"),
        ("page_status_changed", "published"),
    ]
