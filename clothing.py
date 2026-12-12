from db import get_connection
import closets
def getClothing(user_id, clothing_id):
    with get_connection() as conn:
        try:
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
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

def getAllClothing(user_id):
    with get_connection() as conn:
        try:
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
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        
def updateClothing(user_id, clothing_id, clothing_type, clothing_color, clothing_material):
    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                if(validateClothing(clothing_id, user_id)):
                    cur.execute('''
                                UPDATE "Clothing"
                                SET "type" = %s, "color" = %s, "material" = %s 
                                WHERE "clothing_id" = %s
                                ''',
                                ( clothing_type, clothing_color, clothing_material, clothing_id),)
                    conn.commit()
                    return f"{clothing_id} was updated successfully"
                else:
                    raise ValueError("Clothing item not found")
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

def addClothing(user_id, clothing_type, color, clothing_material, closet_id):
    if not closets.validateCloset(closet_id, user_id): raise ValueError("Closet not found")
    with get_connection() as conn:
        try:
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
                    cur.close()
                    conn.commit()
                    return clothing_id
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

def deleteClothing(user_id, clothing_id, closet_id):
    if not closets.validateCloset(closet_id, user_id): raise ValueError("Closet not found")
    with get_connection() as conn:
        try:
                with conn.cursor() as cur:
                    cur.execute('''
                                SELECT "is_default" 
                                  FROM "Closet"
                                 WHERE "closet_id" = %s
                                ''',
                                (closet_id,),)
                    is_default = cur.fetchone()[0]
                    cur.execute('''
                                DELETE FROM "Storage" 
                                 WHERE "clothing_id" = %s AND "closet_id" = %s
                                ''',
                                (clothing_id, closet_id,),)
                    if is_default:
                        cur.execute('''
                                    DELETE FROM "Clothing" 
                                     WHERE "clothing_id" = %s 
                                    ''',
                                    (clothing_id,),)
                    conn.commit()
                    cur.close()
                    return f"{clothing_id} was removed from {closet_id}"
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
            
def validateClothing(clothing_id, user_id):
    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute('''
                            SELECT *
                            FROM "Clothing" 
                            JOIN "Storage" using("clothing_id") 
                            JOIN "Closet" using("closet_id")
                            WHERE "clothing_id"= %s AND "user_id" = %s
                            ''',
                            (clothing_id, user_id,),)
                return cur.fetchone() is not None
        except Exception:
            return False
        finally:
            conn.close()