from digicloset.db import get_connection


class Closet:
    def __init__(self, closet_id, closetName, user_id=None, is_default=False, item_count=0):
        self.closet_id = closet_id
        self.closetName = closetName
        self.user_id = user_id
        self.is_default = is_default
        self.item_count = item_count  # how many clothing items are in this closet

    def __str__(self):
        return (f"Closet: {self.closetName} (ID {self.closet_id}) - {self.item_count} items"
                + (" [default]" if self.is_default else ""))

    def __repr__(self):
        return (f"Closet(closet_id={self.closet_id}, closetName={self.closetName!r}, "
                f"user_id={self.user_id}, is_default={self.is_default})")


def getClosets(user_id):
    """Return a list of the user's Closet objects, default closet first."""
    with get_connection() as conn, conn.cursor() as cur:
        # LEFT JOIN + COUNT counts each closet's clothing (0 for an empty closet)
        cur.execute(
            'SELECT c.closet_id, c.closet_name, c.user_id, c.is_default, COUNT(s.clothing_id) '
            'FROM "Closet" c LEFT JOIN "Storage" s ON s.closet_id = c.closet_id '
            'WHERE c.user_id = %s '
            'GROUP BY c.closet_id, c.closet_name, c.user_id, c.is_default '
            'ORDER BY c.is_default DESC, c.closet_name',
            (user_id,),
        )
        return [Closet(*row) for row in cur.fetchall()]


def getClosetID(user_id):
    """Return the ID of the user's default closet, or None if the user has none."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            'SELECT closet_id FROM "Closet" WHERE user_id = %s AND is_default',
            (user_id,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def getClosetName(closet_id, user_id):
    """Return the name of one of the user's closets, or None if it isn't theirs."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            'SELECT closet_name FROM "Closet" WHERE closet_id = %s AND user_id = %s',
            (closet_id, user_id),
        )
        row = cur.fetchone()
    return row[0] if row else None


def updateCloset(newClosetName, closet_id, user_id):
    """Rename one of the user's closets. Raises ValueError on bad input."""
    validateName(newClosetName)
    if NameExists(newClosetName, user_id):
        # Renaming a closet to the name it already has: nothing to change, so not an error
        if getClosetName(closet_id, user_id) == newClosetName:
            return "That is already the closet's name"
        raise ValueError("Closet Name already exists")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            # user_id in the WHERE clause stops users renaming someone else's closet
            cursor.execute(
                'UPDATE "Closet" SET closet_name = %s WHERE closet_id = %s AND user_id = %s',
                (newClosetName, closet_id, user_id),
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


def addCloset(closetName, user_id):
    """Create a new closet for the user and return a Closet object."""
    validateName(closetName)
    if NameExists(closetName, user_id):
        raise ValueError("Closet Name already exists")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'INSERT INTO "Closet" (closet_name, user_id) VALUES (%s, %s) RETURNING closet_id',
                (closetName, user_id),  # parameterized to prevent SQL injection
            )
            closet_id = cursor.fetchone()[0]  # grab the new closet ID from the result
        conn.commit()
    except Exception:
        conn.rollback()  # undo the partial transaction if anything failed
        raise  # re-raise so the caller still sees the error
    finally:
        conn.close()  # always close the connection, success or failure

    return Closet(closet_id, closetName, user_id, False)


def removeCloset(closet_id, user_id):
    """Delete one of the user's closets.

    The default closet cannot be deleted. Clothing in the deleted closet is moved
    to the user's default closet so it isn't lost. Outfits in the deleted closet
    (and their wear history) are deleted.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'SELECT is_default FROM "Closet" WHERE closet_id = %s AND user_id = %s',
                (closet_id, user_id),
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Closet does not exist")
            if row[0]:
                raise ValueError("Cannot delete default closet")

            cursor.execute(
                'SELECT closet_id FROM "Closet" WHERE user_id = %s AND is_default',
                (user_id,),
            )
            default_id = cursor.fetchone()[0]

            # 1. Delete the closet's outfits first. Their Wearing rows point at this
            #    closet's Storage rows and would block moving the clothing below.
            cursor.execute('DELETE FROM "Outfits" WHERE closet_id = %s', (closet_id,))
            # 2. Items already in the default closet just leave this closet
            cursor.execute(
                'DELETE FROM "Storage" s WHERE s.closet_id = %s AND EXISTS '
                '(SELECT 1 FROM "Storage" d WHERE d.closet_id = %s AND d.clothing_id = s.clothing_id)',
                (closet_id, default_id),
            )
            # 3. Everything else moves to the default closet
            cursor.execute(
                'UPDATE "Storage" SET closet_id = %s WHERE closet_id = %s',
                (default_id, closet_id),
            )
            # 4. Now the closet is empty and can go
            cursor.execute('DELETE FROM "Closet" WHERE closet_id = %s', (closet_id,))
        conn.commit()
        return "Closet deleted successfully"
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def NameExists(closetName, user_id):
    """Return True if this user already has a closet with this name."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT 1 FROM "Closet" WHERE closet_name = %s AND user_id = %s',
            (closetName, user_id),
        )
        return cursor.fetchone() is not None


def validateName(closetName):
    if not closetName:
        raise ValueError("Closet Name cannot be empty")
    if len(closetName) < 5 or len(closetName) > 20:  # matches the database's Varchar(20)
        raise ValueError("Closet Name must be at least 5 characters long and no more than 20")
    if not closetName.isalnum():
        raise ValueError("Closet Name must contain only alphanumeric characters")

def validateCloset(closet_id, user_id):
    with get_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    'SELECT * FROM "Closet" WHERE closet_id = %s AND user_id = %s',
                    (closet_id, user_id),
                )
                return cursor.fetchone() is not None
        except Exception:
            return False
        finally:
            conn.close()
    