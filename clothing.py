from db import get_connection
import closets
   
def get_clothing(user_id, clothing_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT "Clothing_Name", "Type", "Color", "Material", "user_ID" FROM "Clothing" JOIN "Storage" using("Clothing_ID") JOIN Closet using(Closet_ID) WHERE "user_ID" = %s AND "Clothing_ID" = %s',(user_id, clothing_id),)
            return cur.fetchall()

def get_all_clothing(user_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT "Clothing_Name", "Type", "Color", "Material", "user_ID" FROM "Clothing" JOIN "Storage" using("Clothing_ID") JOIN Closet using(Closet_ID) WHERE "user_ID" = %s',(user_id,),)
            return cur.fetchall()
        
def update_clothing(clothing_id, clothing_name, clothing_type, color, material):
    with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('UPDATE "Clothing" SET "Clothing_Name" = %s, "Type" = %s, "Color" = %s, "Material" = %s WHERE clothing_id = %s',(clothing_name, clothing_type, color, material, clothing_id),)
                return cur.close()

#TODO: Change add clothing to get the clothing id in a better way
def add_clothing(clothing_id,clothing_type, color, closet_id):
    with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute('INSERT INTO "Clothing" (clothing_id, type, color, closet_id) VALUES (%s, %s, %s, %s)',(clothing_id, clothing_type, color, closet_id),)
                    return cur.close()

def delete_clothing(clothing_id):
    with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute('DELETE FROM "Clothing" WHERE clothing_id = %s',(clothing_id,),)
                    return cur.close()

