"""clothing.py: add, view, edit and delete a user's clothing (Clothing and Storage tables).

Rule: the user's Default closet holds ALL of their clothing. An item can also be
in any number of other closets (one Storage row per closet). Removing an item
from the Default closet deletes it everywhere.
Every function takes user_id first and checks the user owns the item/closet.
"""
from psycopg.errors import UniqueViolation

from digicloset.db import get_connection
from digicloset import closets


def getClothing(user_id, clothing_id):
    """Return the item's (type, color, material, user_id) row in a list, or [] if it isn't the user's."""
    # Read from the default closet only (it holds all of the user's clothing),
    # so the item comes back once instead of once per closet it's in.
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
                            AND "is_default"
                            ''',
                            (user_id, clothing_id),)
                return cur.fetchall()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

def getClothingInCloset(user_id, closet_id):
    """Return the clothing in one of the user's closets as
    (clothing_id, type, color, material, user_id) rows, same shape as getAllClothing.

    Raises ValueError if the closet isn't the user's.
    """
    if not closets.validateCloset(closet_id, user_id):
        raise ValueError("Closet not found")
    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute('''
                            SELECT "clothing_id", "type", "color", "material", "user_id"
                            FROM "Clothing"
                            JOIN "Storage" using("clothing_id")
                            JOIN "Closet" using("closet_id")
                            WHERE "user_id" = %s AND "closet_id" = %s
                            ORDER BY "clothing_id"
                            ''',
                            (user_id, closet_id),)
                return cur.fetchall()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

def getAllClothing(user_id):
    """Return all of the user's clothing as (clothing_id, type, color, material, user_id) rows."""
    # The default closet holds ALL of a user's clothing, so reading only that
    # closet lists every item exactly once (no duplicates from other closets).
    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute('''
                            SELECT "clothing_id","type", "color", "material", "user_id"
                            FROM "Clothing"
                            JOIN "Storage" using("clothing_id")
                            JOIN "Closet" using("closet_id")
                            WHERE "user_id" = %s AND "is_default"
                            ORDER BY "clothing_id"
                            ''',
                            (user_id,),)
                return cur.fetchall()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        
def updateClothing(user_id, clothing_id, clothing_type, clothing_color, clothing_material):
    """Change an item's type, color and material. Raises ValueError if blank or not the user's."""
    # Check the text before touching the database (raises ValueError if any is blank)
    clothing_type, clothing_color, clothing_material = validateFields(clothing_type, clothing_color, clothing_material)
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
    """Create a new item in closet_id (and the Default closet) and return its clothing_id."""
    if not closets.validateCloset(closet_id, user_id): raise ValueError("Closet not found")
    # Check the text before touching the database (raises ValueError if any is blank)
    clothing_type, color, clothing_material = validateFields(clothing_type, color, clothing_material)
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
                    # Rule: the default closet holds ALL of a user's clothing.
                    # If the item went into another closet, also put it in the default one.
                    cur.execute('''
                                SELECT "closet_id"
                                  FROM "Closet"
                                 WHERE "user_id" = %s AND "is_default"
                                ''',
                                (user_id,),)
                    default_id = cur.fetchone()[0]
                    if default_id != closet_id:
                        cur.execute('''
                                    INSERT INTO "Storage" ("clothing_id", "closet_id")
                                    VALUES (%s, %s)
                                    ''',
                                    (clothing_id, default_id),)
                    cur.close()
                    conn.commit()
                    return clothing_id
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

def deleteClothing(user_id, clothing_id, closet_id):
    """Remove an item from one closet. From the Default closet, this deletes the item everywhere."""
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
                    # Nothing was removed, so the item isn't in this closet. Stop here,
                    # otherwise the default-closet delete below could remove another
                    # user's clothing. The except below rolls the transaction back.
                    if cur.rowcount == 0:
                        raise ValueError("That item is not in this closet")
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

def addToCloset(user_id, clothing_id, closet_id):
    """Put a clothing item the user already owns into another of their closets.

    The item stays in its other closets (every item is always in the default closet).
    To MOVE an item, call this and then deleteClothing on the old closet.
    Raises ValueError if the item or closet isn't the user's, or it's already there.
    """
    if not validateClothing(clothing_id, user_id):
        raise ValueError("Clothing item not found")
    if not closets.validateCloset(closet_id, user_id):
        raise ValueError("Closet not found")
    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute('''
                            INSERT INTO "Storage" ("clothing_id", "closet_id")
                            VALUES (%s, %s)
                            ''',
                            (clothing_id, closet_id),)
            conn.commit()
            return f"{clothing_id} was added to {closet_id}"
        except UniqueViolation:
            # The Storage table allows each item only once per closet
            conn.rollback()
            raise ValueError("That item is already in this closet") from None
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

def validateClothing(clothing_id, user_id):
    """Return True if the item belongs to the user."""
    # Every item a user owns is in their default closet, so checking there
    # is enough to prove ownership.
    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute('''
                            SELECT *
                            FROM "Clothing"
                            JOIN "Storage" using("clothing_id")
                            JOIN "Closet" using("closet_id")
                            WHERE "clothing_id"= %s AND "user_id" = %s
                            AND "is_default"
                            ''',
                            (clothing_id, user_id,),)
                return cur.fetchone() is not None
        except Exception:
            return False
        finally:
            conn.close()

def validateFields(clothing_type, color, material):
    """Strip the three text fields and raise ValueError if any is blank. Returns the stripped values."""
    """Strip spaces from type, color and material and return them.

    Raises ValueError if any of them is blank (the database also rejects blanks).
    """
    clothing_type, color, material = clothing_type.strip(), color.strip(), material.strip()
    if not clothing_type:
        raise ValueError("Type cannot be empty")
    if not color:
        raise ValueError("Color cannot be empty")
    if not material:
        raise ValueError("Material cannot be empty")
    return clothing_type, color, material
