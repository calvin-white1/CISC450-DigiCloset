from db import get_connection
import closets
   
def getClothing(user_id, clothing_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('''
                        SELECT "type", "color", "material", "user_id" 
                          FROM "Clothing" 
                          JOIN "Storage" using("clothing_id") 
                          JOIN "Closet" using("closet_id") 
                         WHERE "user_id" = %s 
                           AND "clothing_id" = %s
                        ''',
                        (user_id, clothing_id),)
            return cur.fetchall()

def getAllClothing(user_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('''
                        SELECT "clothing_id","type", "color", "material", "user_id"
                          FROM "Clothing" 
                          JOIN "Storage" using("clothing_id") 
                          JOIN "Closet" using("closet_id")
                         WHERE "user_id" = %s
                        ''',
                        (user_id,),)
            return cur.fetchall()
        
def updateClothing(clothing_id, clothing_type, clothing_color, clothing_material):
    with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('''
                            UPDATE "Clothing"
                               SET "type" = %s, "color" = %s, "material" = %s 
                             WHERE "clothing_id" = %s
                            ''',
                            ( clothing_type, clothing_color, clothing_material, clothing_id),)
                return cur.close()

def addClothing(clothing_type, color, clothing_material, closet_id):
    with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute('''
                                INSERT INTO "Clothing" ("type", "color", "material") 
                                VALUES (%s, %s, %s) 
                                RETURNING "clothing_id"
                                ''',
                                (clothing_type, color, clothing_material),)
                    clothing_id = cur.fetchone()[0]
                    cur.execute('''
                                INSERT INTO "Storage" ("clothing_id", "closet_id") 
                                VALUES (%s, %s)
                                ''',
                                (clothing_id, closet_id),)
                    return cur.close()

def deleteClothing(clothing_id):
    with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute('''
                                DELETE FROM "Clothing"
                                 WHERE "clothing_id" = %s
                                ''',
                                (clothing_id,),)
                    return cur.close()

