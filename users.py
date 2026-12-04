from db import get_connection

def create_user(username, password):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('INSERT INTO "User" (username, password) VALUES (%s, %s) RETURNING "user_ID"', (username, password))
            return cur.fetchone()[0]

