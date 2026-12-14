from datetime import date

from psycopg.errors import ForeignKeyViolation, UniqueViolation

from digicloset.db import get_connection


class OutfitItem:
    """One clothing item inside an outfit."""
    def __init__(self, clothing_id, type, color, material):
        self.clothing_id = clothing_id
        self.type = type
        self.color = color
        self.material = material

    def __str__(self):
        return f"{self.color} {self.type} ({self.material})"

    def __repr__(self):
        return (f"OutfitItem(clothing_id={self.clothing_id}, type={self.type!r}, "
                f"color={self.color!r}, material={self.material!r})")


class Outfit:
    def __init__(self, outfit_id, closet_id, name, items):
        self.outfit_id = outfit_id
        self.closet_id = closet_id
        self.name = name
        self.items = items   # items = list of OutfitItem

    def __str__(self):
        count = len(self.items)
        return f"Outfit: {self.name} (ID {self.outfit_id}) with {count} items"

    def __repr__(self):
        return f"Outfit(outfit_id={self.outfit_id}, closet_id={self.closet_id}, name={self.name!r}, items={self.items!r})"

    def item_count(self):
        """Return the number of items in this outfit."""
        return len(self.items)

    def is_empty(self):
        """Return True if this outfit has no items."""
        return len(self.items) == 0

    def has_item(self, clothing_id):
        """Return True if this outfit contains the given clothing_id."""
        return any(item.clothing_id == clothing_id for item in self.items)

    def describe(self):
        """Return a string description of this outfit and its items."""
        description = f"Outfit: {self.name} (ID {self.outfit_id})\n"
        if self.is_empty():
            description += "  No items in this outfit.\n"
        else:
            for item in self.items:
                description += f"  - {item}\n"
        return description

    def is_in_closet(self, closet_id):
        """Return True if this outfit belongs to the given closet_id."""
        return self.closet_id == closet_id

def create_outfit(user_id, closet_id, outfit_name):
    """Create an empty outfit in one of the user's closets and return an Outfit object.

    Raises ValueError if the name is invalid, the closet isn't the user's,
    or the closet already has an outfit with that name.
    """
    outfit_name = outfit_name.strip()
    validate_outfit_name(outfit_name)

    if not closet_belongs_to_user(closet_id, user_id):
        raise ValueError("Closet does not exist")
    if outfit_name_exists(closet_id, outfit_name):
        raise ValueError("This closet already has an outfit with that name")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'INSERT INTO "Outfits" (outfit_name, closet_id) '
                'VALUES (%s, %s) RETURNING outfit_id',
                (outfit_name, closet_id),
            )
            outfit_id = cursor.fetchone()[0]
        conn.commit()
    except UniqueViolation:
        # Same name was created at the same moment (e.g. on another device)
        conn.rollback()
        raise ValueError("This closet already has an outfit with that name") from None
    except ForeignKeyViolation:
        # The closet was deleted between our check and the insert
        conn.rollback()
        raise ValueError("Closet does not exist") from None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return Outfit(outfit_id, closet_id, outfit_name, [])


def get_outfit(user_id, outfit_id):
    """Return the Outfit (with its items) if it belongs to the user, otherwise None."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT o.outfit_id, o.closet_id, o.outfit_name '
            'FROM "Outfits" o JOIN "Closet" c ON c.closet_id = o.closet_id '
            'WHERE o.outfit_id = %s AND c.user_id = %s',
            (outfit_id, user_id),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        items = _get_items(cursor, outfit_id)
    return Outfit(row[0], row[1], row[2], items)


def get_outfits(user_id, closet_id=None):
    """Return a list of the user's Outfit objects, optionally only from one closet."""
    query = ('SELECT o.outfit_id, o.closet_id, o.outfit_name '
             'FROM "Outfits" o JOIN "Closet" c ON c.closet_id = o.closet_id '
             'WHERE c.user_id = %s')
    params = [user_id]
    if closet_id is not None:
        query += ' AND o.closet_id = %s'
        params.append(closet_id)
    query += ' ORDER BY o.outfit_name'

    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [Outfit(r[0], r[1], r[2], _get_items(cursor, r[0])) for r in rows]


def rename_outfit(user_id, outfit_id, new_name):
    """Rename one of the user's outfits. Raises ValueError on bad input."""
    new_name = new_name.strip()
    validate_outfit_name(new_name)

    closet_id = _get_owned_closet_id(user_id, outfit_id)
    # Renaming to the name it already has: nothing to change, so not an error
    if get_outfit(user_id, outfit_id).name == new_name:
        return "That is already the outfit's name"
    if outfit_name_exists(closet_id, new_name):
        raise ValueError("This closet already has an outfit with that name")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'UPDATE "Outfits" SET outfit_name = %s WHERE outfit_id = %s',
                (new_name, outfit_id),
            )
        conn.commit()
    except UniqueViolation:
        conn.rollback()
        raise ValueError("This closet already has an outfit with that name") from None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return "Outfit renamed successfully"


def move_outfit(user_id, outfit_id, new_closet_id):
    """Move one of the user's outfits to another of their closets, keeping its items,
    name and wear history.

    An outfit's items must live in the same closet as the outfit (a database rule),
    so this also makes sure each item is in the destination closet, adding it there
    if needed. The item stays in its other closets too. Raises ValueError if the
    outfit or destination closet isn't the user's, or the destination already has an
    outfit with this name.
    """
    old_closet_id = _get_owned_closet_id(user_id, outfit_id)  # raises if not the user's
    if new_closet_id == old_closet_id:
        return "The outfit is already in that closet"
    if not closet_belongs_to_user(new_closet_id, user_id):
        raise ValueError("Closet does not exist")

    outfit = get_outfit(user_id, outfit_id)
    if outfit_name_exists(new_closet_id, outfit.name):
        raise ValueError("That closet already has an outfit with that name")

    item_ids = [item.clothing_id for item in outfit.items]

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            # The Wearing rows point at (outfit_id, old_closet_id). Drop them first so
            # the outfit's closet can change without breaking the foreign keys.
            cursor.execute('DELETE FROM "Wearing" WHERE outfit_id = %s', (outfit_id,))

            # Move the outfit itself.
            cursor.execute(
                'UPDATE "Outfits" SET closet_id = %s WHERE outfit_id = %s',
                (new_closet_id, outfit_id),
            )

            # Put each item into the destination closet if it isn't already there,
            # then re-link it to the outfit under the new closet.
            for clothing_id in item_ids:
                cursor.execute(
                    'INSERT INTO "Storage" (clothing_id, closet_id) VALUES (%s, %s) '
                    'ON CONFLICT (clothing_id, closet_id) DO NOTHING',
                    (clothing_id, new_closet_id),
                )
                cursor.execute(
                    'INSERT INTO "Wearing" (outfit_id, clothing_id, closet_id) '
                    'VALUES (%s, %s, %s)',
                    (outfit_id, clothing_id, new_closet_id),
                )
        conn.commit()
    except UniqueViolation:
        conn.rollback()
        raise ValueError("That closet already has an outfit with that name") from None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return "Outfit moved successfully"


def delete_outfit(user_id, outfit_id):
    """Delete one of the user's outfits.

    Its item links (Wearing) and wear history (Usage) are removed by ON DELETE CASCADE.
    The clothing items themselves are NOT deleted.
    """
    _get_owned_closet_id(user_id, outfit_id)  # raises if not the user's

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute('DELETE FROM "Outfits" WHERE outfit_id = %s', (outfit_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return "Outfit deleted successfully"

def add_item(user_id, outfit_id, clothing_id):
    """Add a clothing item to an outfit.

    The item must be stored in the same closet as the outfit (the database
    enforces this too). Raises ValueError otherwise.
    """
    closet_id = _get_owned_closet_id(user_id, outfit_id)

    if not item_in_closet(clothing_id, closet_id):
        raise ValueError("That item is not in this outfit's closet")
    if item_in_outfit(outfit_id, clothing_id):
        raise ValueError("That item is already in this outfit")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'INSERT INTO "Wearing" (outfit_id, clothing_id, closet_id) '
                'VALUES (%s, %s, %s)',
                (outfit_id, clothing_id, closet_id),
            )
        conn.commit()
    except UniqueViolation:
        conn.rollback()
        raise ValueError("That item is already in this outfit") from None
    except ForeignKeyViolation:
        # The outfit was deleted, or the item left the closet, just before the insert
        conn.rollback()
        raise ValueError("That outfit or item no longer exists") from None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return "Item added to outfit"


def remove_item(user_id, outfit_id, clothing_id):
    """Remove a clothing item from an outfit (the item stays in the closet)."""
    _get_owned_closet_id(user_id, outfit_id)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'DELETE FROM "Wearing" WHERE outfit_id = %s AND clothing_id = %s',
                (outfit_id, clothing_id),
            )
            if cursor.rowcount == 0:
                raise ValueError("That item is not in this outfit")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return "Item removed from outfit"


def log_wear(user_id, outfit_id, date_worn=None):
    """Record that an outfit was worn on date_worn (default: today).

    Raises ValueError if the date is in the future or was already logged.
    """
    if date_worn is None:
        date_worn = date.today()
    validate_date_worn(date_worn)
    _get_owned_closet_id(user_id, outfit_id)

    if wear_logged(outfit_id, date_worn):
        raise ValueError("This outfit is already logged for that day")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'INSERT INTO "Usage" (outfit_id, date_worn) VALUES (%s, %s) RETURNING usage_id',
                (outfit_id, date_worn),
            )
            usage_id = cursor.fetchone()[0]
        conn.commit()
    except UniqueViolation:
        conn.rollback()
        raise ValueError("This outfit is already logged for that day") from None
    except ForeignKeyViolation:
        conn.rollback()
        raise ValueError("Outfit does not exist") from None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return usage_id


def get_wear_history(user_id, outfit_id):
    """Return a list of dates the outfit was worn, newest first."""
    _get_owned_closet_id(user_id, outfit_id)
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT date_worn FROM "Usage" WHERE outfit_id = %s ORDER BY date_worn DESC',
            (outfit_id,),
        )
        return [row[0] for row in cursor.fetchall()]


def closet_belongs_to_user(closet_id, user_id):
    """Return True if this closet belongs to this user."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT 1 FROM "Closet" WHERE closet_id = %s AND user_id = %s',
            (closet_id, user_id),
        )
        return cursor.fetchone() is not None


def outfit_name_exists(closet_id, outfit_name):
    """Return True if this closet already has an outfit with this name."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT 1 FROM "Outfits" WHERE closet_id = %s AND outfit_name = %s',
            (closet_id, outfit_name.strip()),
        )
        return cursor.fetchone() is not None


def item_in_closet(clothing_id, closet_id):
    """Return True if this clothing item is stored in this closet."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT 1 FROM "Storage" WHERE clothing_id = %s AND closet_id = %s',
            (clothing_id, closet_id),
        )
        return cursor.fetchone() is not None


def item_in_outfit(outfit_id, clothing_id):
    """Return True if this clothing item is already part of this outfit."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT 1 FROM "Wearing" WHERE outfit_id = %s AND clothing_id = %s',
            (outfit_id, clothing_id),
        )
        return cursor.fetchone() is not None


def wear_logged(outfit_id, date_worn):
    """Return True if this outfit is already logged as worn on this date."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT 1 FROM "Usage" WHERE outfit_id = %s AND date_worn = %s',
            (outfit_id, date_worn),
        )
        return cursor.fetchone() is not None


def validate_outfit_name(outfit_name):
    if not outfit_name or not outfit_name.strip():
        raise ValueError("Outfit name cannot be empty")
    if len(outfit_name.strip()) > 20:
        raise ValueError("Outfit name must be 20 characters or fewer")


def validate_date_worn(date_worn):
    if not isinstance(date_worn, date):
        raise ValueError("Date worn must be a date")
    if date_worn > date.today():
        raise ValueError("Date worn cannot be in the future")


def _get_owned_closet_id(user_id, outfit_id):
    """Return the outfit's closet_id if the user owns it; raise ValueError otherwise."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT o.closet_id FROM "Outfits" o JOIN "Closet" c ON c.closet_id = o.closet_id '
            'WHERE o.outfit_id = %s AND c.user_id = %s',
            (outfit_id, user_id),
        )
        row = cursor.fetchone()
    if row is None:
        raise ValueError("Outfit does not exist")
    return row[0]


def _get_items(cursor, outfit_id):
    """Return the OutfitItem list for an outfit, using an open cursor."""
    cursor.execute(
        'SELECT cl.clothing_id, cl.type, cl.color, cl.material '
        'FROM "Wearing" w JOIN "Clothing" cl ON cl.clothing_id = w.clothing_id '
        'WHERE w.outfit_id = %s ORDER BY cl.type',
        (outfit_id,),
    )
    return [OutfitItem(*row) for row in cursor.fetchall()]
