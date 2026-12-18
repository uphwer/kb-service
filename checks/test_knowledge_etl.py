import runpy
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock

module = Path(__file__).resolve().parents[1] / "dags" / "etl_knowledge_analytics.py"
etl = runpy.run_path(str(module), run_name="__main__")
DAY = "2026-03-01"
NEXT = "2026-03-02"


class KnowledgeETL(unittest.TestCase):
    def test_counts_by_creation_date(self):
        data = {
            "spaces": [[1], [2]],
            "pages": [[10, 1, DAY, " Published "], [11, 1, DAY, "draft"],
                      [12, 2, NEXT, "archived"], [13, 9, DAY, "draft"]],
            "comments": [[1, 10, DAY], [2, 10, DAY], [2, 10, DAY],
                         [3, 11, NEXT], [4, 99, DAY]],
        }
        self.assertEqual(etl["aggregate"](data), [
            [1, DAY, 2, 1, 2], [1, NEXT, 0, 0, 1], [2, NEXT, 1, 0, 0]
        ])

    def test_repeat_and_removed_key(self):
        client = Mock()
        client.query.return_value.result_rows = [(1, DAY), (2, NEXT)]
        for _ in range(2):
            self.assertEqual(etl["write_stats"](client, [[1, DAY, 1, 1, 0]]), 2)
            client.insert.assert_called_with("space_daily_stats", [
                [1, date.fromisoformat(DAY), 1, 1, 0],
                [2, date.fromisoformat(NEXT), 0, 0, 0]
            ], column_names=etl["COLUMNS"])

    def test_empty(self):
        client = Mock()
        client.query.return_value.result_rows = []
        self.assertEqual(etl["write_stats"](client, []), 0)
        client.insert.assert_not_called()
