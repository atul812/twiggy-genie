# Shared DDL for Alembic and the lightweight SQLite test adapter.
TABLES = {
    "users": "id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password TEXT",
    "profiles": "uid TEXT PRIMARY KEY REFERENCES users(id), data TEXT NOT NULL",
    "addresses": "uid TEXT PRIMARY KEY REFERENCES users(id), data TEXT NOT NULL",
    "sessions": "digest TEXT PRIMARY KEY, uid TEXT REFERENCES users(id), expires BIGINT NOT NULL",
    "mcp_tokens": "digest TEXT PRIMARY KEY, uid TEXT REFERENCES users(id), expires BIGINT NOT NULL",
    "restaurants": "id TEXT PRIMARY KEY, data TEXT NOT NULL",
    "dishes": "id TEXT PRIMARY KEY, restaurant_id TEXT REFERENCES restaurants(id), data TEXT NOT NULL",
    "carts": "uid TEXT PRIMARY KEY REFERENCES users(id), version INTEGER DEFAULT 0, rules TEXT DEFAULT '{}'",
    "cart_items": "uid TEXT REFERENCES carts(uid), dish TEXT REFERENCES dishes(id), quantity INTEGER CHECK(quantity>0), PRIMARY KEY(uid,dish)",
    "confirmations": """id TEXT PRIMARY KEY, uid TEXT REFERENCES carts(uid), snapshot TEXT NOT NULL,
        expires BIGINT NOT NULL, stage INTEGER NOT NULL, used INTEGER DEFAULT 0""",
    "orders": "id TEXT PRIMARY KEY, uid TEXT REFERENCES users(id), created BIGINT, summary TEXT, cancelled BIGINT",
    "order_items": "oid TEXT REFERENCES orders(id), dish TEXT REFERENCES dishes(id), data TEXT, PRIMARY KEY(oid,dish)",
    "status_history": "oid TEXT REFERENCES orders(id), status TEXT, at_time BIGINT, PRIMARY KEY(oid,status)",
    "conversations": "id TEXT PRIMARY KEY, uid TEXT REFERENCES users(id), title TEXT, updated BIGINT, pending TEXT",
    "messages": "id TEXT PRIMARY KEY, cid TEXT REFERENCES conversations(id), at_time BIGINT, data TEXT",
    "tool_executions": "id TEXT PRIMARY KEY, mid TEXT REFERENCES messages(id), data TEXT",
}
DDL = [f"CREATE TABLE IF NOT EXISTS {name} ({cols})" for name,cols in TABLES.items()]
DDL += ["CREATE INDEX IF NOT EXISTS menu_restaurant ON dishes(restaurant_id)",
        "CREATE INDEX IF NOT EXISTS orders_user ON orders(uid,created)",
        "CREATE INDEX IF NOT EXISTS messages_chat ON messages(cid,at_time)",
        "CREATE INDEX IF NOT EXISTS chats_user ON conversations(uid,updated)"]

