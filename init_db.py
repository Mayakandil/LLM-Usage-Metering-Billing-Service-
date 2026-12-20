from database import get_connection


def create_tables(connection):
    with connection.cursor() as cursor:

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                plan TEXT NOT NULL DEFAULT 'free'
                    CHECK (plan IN ('free', 'pro')),
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usage_events (
                id SERIAL PRIMARY KEY,
                customer_id INTEGER NOT NULL REFERENCES customers(id),
                event_id TEXT UNIQUE NOT NULL,
                api_calls INTEGER NOT NULL CHECK (api_calls >= 0),
                ai_tokens INTEGER NOT NULL CHECK (ai_tokens >= 0),
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
        """)


if __name__ == "__main__":
    with get_connection() as connection:
        create_tables(connection)

    print("Tables created successfully!")