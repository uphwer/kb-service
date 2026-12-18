"""Daily rebuild for small knowledge bases. Dates are UTC."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone

COLUMNS = ["space_id", "day", "pages_count", "published_count", "comments_count"]


def aggregate(data):
    spaces = {row[0] for row in data["spaces"]}
    pages = {}
    counts = defaultdict(lambda: [0, 0, 0])
    for page_id, space_id, day, status in data["pages"]:
        if space_id not in spaces or day is None or page_id in pages:
            continue
        pages[page_id] = space_id
        row = counts[space_id, day]
        row[0] += 1
        row[1] += (status or "").strip().lower() == "published"

    seen = set()
    for comment_id, page_id, day in data["comments"]:
        if page_id not in pages or day is None or comment_id in seen:
            continue
        seen.add(comment_id)
        counts[pages[page_id], day][2] += 1
    return [[sid, day, *values] for (sid, day), values in sorted(counts.items())]


def prepare_insert(rows, previous_keys):
    # A deleted last page/comment must not leave its old total visible.
    current = {(r[0], r[1]) for r in rows}
    return rows + [[sid, day, 0, 0, 0] for sid, day in previous_keys
                   if (sid, day) not in current]


def read_snapshot(conn):
    with conn.cursor() as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        cur.execute("SET LOCAL TIME ZONE 'UTC'")
        cur.execute("SELECT id FROM spaces")
        spaces = cur.fetchall()
        cur.execute("SELECT id, space_id, created_at::date::text, status FROM pages")
        pages = cur.fetchall()
        cur.execute("SELECT id, page_id, created_at::date::text FROM comments")
        return {"spaces": spaces, "pages": pages, "comments": cur.fetchall()}


def write_stats(client, rows):
    previous = client.query(
        "SELECT space_id, toString(day) FROM space_daily_stats FINAL "
        "WHERE pages_count > 0 OR comments_count > 0"
    ).result_rows
    batch = prepare_insert(rows, previous)
    if batch:
        client.insert("space_daily_stats", [
            [sid, datetime.fromisoformat(day).date(), *values]
            for sid, day, *values in batch
        ], column_names=COLUMNS)
    return len(batch)



class ClickHouseHTTP:
    """Use the Airflow image's HTTP client without an extra provider."""
    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, data=b''):
        import requests
        c = self.conn
        response = requests.post(
            f"http://{c.host}:{c.port or 8123}/",
            params={"database": c.schema or "kb", "query": sql},
            auth=(c.login or "default", c.password or ""),
            data=data, timeout=(5, 60)
        )
        response.raise_for_status()
        return response

    def query(self, sql):
        from types import SimpleNamespace
        result = self.execute(sql + " FORMAT JSONCompact").json()
        return SimpleNamespace(result_rows=[(int(sid), day) for sid, day in result["data"]])

    def insert(self, table, rows, column_names):
        import json
        payload = "".join(json.dumps(dict(zip(column_names, r)), default=str) + "\n"
                          for r in rows).encode()
        self.execute(f"INSERT INTO {table} FORMAT JSONEachRow", payload)


def build_dag():
    from contextlib import closing
    from airflow.decorators import dag, task
    from airflow.hooks.base import BaseHook

    @dag(dag_id="etl_knowledge_analytics", schedule="@daily",
         start_date=datetime(2024, 1, 1, tzinfo=timezone.utc),
         catchup=False, max_active_runs=1,
         default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
         tags=["knowledge"])
    def pipeline():
        @task(multiple_outputs=False)
        def extract():
            import psycopg2
            pg = BaseHook.get_connection("postgres_kb")
            with closing(psycopg2.connect(
                host=pg.host, port=pg.port or 5432, dbname=pg.schema,
                user=pg.login, password=pg.password, connect_timeout=10
            )) as conn:
                return read_snapshot(conn)

        @task
        def transform(snapshot):
            return aggregate(snapshot)

        @task
        def load(rows):
            client = ClickHouseHTTP(BaseHook.get_connection("clickhouse_kb"))
            return write_stats(client, rows)

        load(transform(extract()))

    return pipeline()


if __name__ != "__main__":
    etl_knowledge_analytics = build_dag()
