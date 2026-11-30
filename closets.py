from db import get_connection


def get_closets(user_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM "Closet" WHERE "user_ID" = %s', (user_id,))
            return cur.fetchall()



        