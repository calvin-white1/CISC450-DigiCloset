from db import get_connection

def get_clothing(user_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM "Clothing" WHERE "user_ID" = %s', (user_id,))
            return cur.fetchall()

def get_all():
    with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT * FROM "Clothing"')
                return cur.fetchall()

def add_clothing(type, color, closet_id):
    with get_connection() as conn:
                with conn.cursor() as cur:
                    clothing_id = cur.execute('SELECT MAX("Clothing_ID") FROM "Clothing"')
                    cur.execute(f'INSERT INTO "Clothing" VALUES ({clothing_id},{type}, {color}, {closet_id});')
                    return cur.close()
    
