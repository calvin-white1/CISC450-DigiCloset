from db import get_connection

import users


class Closet:
    def __init__(self, closet_id, closetName, default=False):
        self.closet_id = closet_id
        self.closetName = closetName
        self.default = default


def get_closets(user_id):
    with get_connection() as conn: #establish a connection to the database
        with conn.cursor() as cur: #create a cursor object to execute SQL queries
            cur.execute('SELECT * FROM "Closet" WHERE "user_ID" = %s', (user_id,)) #find the closet with the userID
            return cur.fetchall()

def update_Closet(newClosetName, closet_id):
    validateName(newClosetName)
    conn = get_connection()
    
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                '''
                UPDATE "Closet"
                SET "Closet_name" = %s
                WHERE "Closet_ID" = %s
                ''',
                (newClosetName, closet_id)
            )

            if cursor.rowcount == 0:
                raise ValueError("Closet does not exist")

        conn.commit()
        return "Closet updated successfully"

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def add_Closests(closetName, user_id):
    
    validateName(closetName)
    
    if NameExists(closetName):
        raise ValueError("Closet Name already exists")
    
    conn = get_connection()
    
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'INSERT INTO "Closet" ("Closet_name", "user_ID") VALUES (%s, %s) RETURNING "Closet_ID"',
                (closetName, user_id),  # parameterized to prevent SQL injection
            )
            closet_id = cursor.fetchone()[0]  # grab the new closet ID from the result
        conn.commit()
    except Exception:
        conn.rollback()  # undo the partial transaction if anything failed
        raise  # re-raise so the caller still sees the error
    finally:
        conn.close()  # always close the connection, success or failure
        
            # Return a Closet object (the password hash stays out of it)
    return Closet(closet_id, closetName)

    
def removeCloset(closet_id):
    
    conn = get_connection()
    if closet_id.isdefault:
        
        raise ValueError("Cannot delete default closet")
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'DELETE FROM "Closet" WHERE "Closet_ID" = %s',
                (closet_id,)
            )
            
            if cursor.rowcount == 0:
                raise ValueError("Closet does not exist")

        conn.commit()
        return "Closet deleted successfully"

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
    
def NameExists(closetName):
    conn = get_connection() #establish a connection to the database
    cursor = conn.cursor() #create a cursor object to execute SQL queries
    cursor.execute('SELECT "Closet_name" FROM "Closet" WHERE "Closet_name" = %s', (closetName,))
    closetName_found = cursor.fetchone() #fetch the first row of the result set
    cursor.close() #close the cursor
    conn.close() #close the database connection
    if closetName_found: #if a closet Name was found, return True; otherwise, return False
        return True
    else:
        return False

def validateName(closetName):
    if not closetName:
        raise ValueError("Closet Name cannot be empty")
    if len(closetName) < 5 or len(closetName) > 10:
        raise ValueError("Closet Name must be at least 5 characters long and no more than 10")
    if not closetName.isalnum():
            raise ValueError("Closet Name must contain only alphanumeric characters")        




    def default_closet (user_id):
        """Create a default closet for a new user."""
        conn = get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    'INSERT INTO "Closet" ("Closet_name", "user_ID") VALUES (%s, %s) RETURNING "Closet_ID"',
                    (f"{user_id}'s Closet", user_id),  # parameterized to prevent SQL injection
                )
                closet_id = cursor.fetchone()[0]  # grab the new closet ID from the result
            conn.commit()
        except Exception:
            conn.rollback()  # undo the partial transaction if anything failed
            raise  # re-raise so the caller still sees the error
        finally:
            default = True
            conn.close()  # always close the connection, success or failure

