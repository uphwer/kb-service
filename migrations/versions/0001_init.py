"""Схема (users, spaces, pages) и seed пользователей."""
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE TABLE users (
        id          SERIAL PRIMARY KEY,
        username    VARCHAR(50)  NOT NULL UNIQUE,
        email       VARCHAR(255) NOT NULL UNIQUE,
        created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
    )""")
    op.execute("""
    CREATE TABLE spaces (
        id          SERIAL PRIMARY KEY,
        name        VARCHAR(100) NOT NULL UNIQUE,
        description TEXT         NOT NULL DEFAULT '',
        owner_id    INTEGER      NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
        created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
    )""")
    op.execute("""
    CREATE TABLE pages (
        id          SERIAL PRIMARY KEY,
        space_id    INTEGER      NOT NULL REFERENCES spaces(id) ON DELETE CASCADE,
        parent_id   INTEGER      REFERENCES pages(id) ON DELETE SET NULL,
        author_id   INTEGER      NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
        title       VARCHAR(200) NOT NULL,
        content     TEXT         NOT NULL DEFAULT '',
        status      VARCHAR(20)  NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft', 'published', 'archived')),
        created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
        updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
    )""")
    # Фильтр "страницы пространства (с данным статусом)"; работает и по одному space_id
    op.execute("CREATE INDEX ix_pages_space_status ON pages (space_id, status)")
    op.execute("""
    INSERT INTO users (username, email) VALUES
        ('alice', 'alice@example.com'),
        ('bob', 'bob@example.com'),
        ('carol', 'carol@example.com')
    """)


def downgrade():
    op.execute("DROP TABLE pages, spaces, users")
