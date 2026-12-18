from uuid import uuid4


def test_page_flow(client):
    user = client.get("/users").json()[0]["id"]
    space = client.post("/spaces", json={"name": f"s-{uuid4()}", "owner_id": user}).json()
    page = client.post("/pages", json={"space_id": space["id"], "author_id": user, "title": "A"}).json()
    assert page["status"] == "draft"
    url = f"/pages/{page['id']}"
    assert client.patch(f"{url}/status", json={"status": "archived"}).status_code == 200
    assert client.patch(f"{url}/status", json={"status": "published"}).status_code == 400
    assert len(client.get(f"/spaces/{space['id']}/pages?status=archived").json()) == 1


def test_errors(client):
    assert client.get("/pages/999999").status_code == 404
    assert client.post("/spaces", json={"name": ""}).status_code == 422
