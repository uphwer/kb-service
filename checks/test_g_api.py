"""Integration smoke test, isolated from the team's PostgreSQL."""
import unittest
from unittest.mock import patch, Mock

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.g_extension import app, original
from app.models import Base, User


class InterfaceTest(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            db.add(User(username="alice", email="alice@example.com"))
            db.commit()

        def session():
            with Session(engine) as db:
                yield db

        for service in (app, original):
            service.dependency_overrides[get_db] = session
            self.addCleanup(service.dependency_overrides.pop, get_db)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_ui_and_data(self):
        c = self.client
        self.assertIn("app.js", c.get("/").text)
        self.assertEqual(c.get("/users").json()[0]["username"], "alice")
        self.assertEqual(c.post("/spaces", json={"name":"Test","owner_id":1}).status_code, 201)
        page = {"title":"First","space_id":1,"author_id":1}
        self.assertEqual(c.post("/pages", json=page).status_code, 201)
        self.assertEqual(c.post("/pages", json=dict(page, parent_id=1)).status_code, 201)
        self.assertEqual(c.get("/spaces/1/pages").json()[1]["parent_id"], 1)
        self.assertEqual(c.put("/pages/1", json={"title":"New","content":"# Hi"}).status_code, 200)
        self.assertEqual(c.get("/pages/1").json()["title"], "New")
        self.assertEqual(c.patch("/pages/1/status", json={"status":"published"}).status_code, 200)
        body = {"page_id":1,"author_id":1,"content":"hello"}
        self.assertEqual(c.post("/comments", json=body).status_code, 201)
        self.assertEqual(c.get("/comments?page_id=1").json()[0]["content"], "hello")
        self.assertEqual(c.post("/comments", json=dict(body,content=" ")).status_code, 422)
        self.assertEqual(c.get("/comments?page_id=99").status_code, 404)
        def result(rows):
            response = Mock()
            response.json.return_value = {"data":rows}
            return response
        with patch("app.g_extension.clickhouse", side_effect=[
            result([{"space_id":"1"}]), result([]), result([{"page_id":"1","views":"4"}])
        ]):
            data = c.get("/analytics/summary").json()
            self.assertEqual(data["top_pages"][0]["title"], "New")
            self.assertEqual(data["space_daily_stats"][0]["space_id"], "1")
        with patch("app.g_extension.clickhouse", side_effect=httpx.ConnectError("offline")), \
                self.assertLogs("app.g_extension", level="WARNING"):
            data = c.get("/analytics/summary").json()
            self.assertEqual(data["pages_by_day"][0]["count"], 2)
            self.assertTrue(data["notice"])
