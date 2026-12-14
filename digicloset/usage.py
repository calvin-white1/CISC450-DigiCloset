"""usage.py: edit the wear history (Usage table) of a user's outfits.

Logging a wear and viewing history are in outfits.py (log_wear, get_wear_history).
This file adds fixing or deleting a logged date and wear statistics. Every
function takes user_id first and checks the user owns the outfit.
"""
from psycopg.errors import UniqueViolation

from digicloset.db import get_connection
from digicloset.outfits import _get_owned_closet_id, validate_date_worn


def update_wear(user_id, outfit_id, old_date, new_date):
    """Change the date of a logged wear from old_date to new_date.

    Raises ValueError if the outfit isn't the user's, new_date is in the future,
    nothing was logged on old_date, or new_date is already logged.
    """
    _get_owned_closet_id(user_id, outfit_id)  # raises "Outfit does not exist" if not the user's
    validate_date_worn(old_date)               # must be a real date
    validate_date_worn(new_date)               # must be a real date, not in the future
    if old_date == new_date:
        return "The date is unchanged"         # nothing to do, so not an error

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'UPDATE "Usage" SET date_worn = %s WHERE outfit_id = %s AND date_worn = %s',
                (new_date, outfit_id, old_date),
            )
            if cursor.rowcount == 0:  # no row matched old_date
                raise ValueError("No wear logged on that date")
        conn.commit()
    except UniqueViolation:
        # The database allows each outfit only once per day
        conn.rollback()
        raise ValueError("This outfit is already logged for that day") from None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return "Wear date updated successfully"


def delete_wear(user_id, outfit_id, date_worn):
    """Delete the wear logged for an outfit on date_worn.

    Raises ValueError if the outfit isn't the user's or nothing was logged that day.
    """
    _get_owned_closet_id(user_id, outfit_id)  # raises "Outfit does not exist" if not the user's
    validate_date_worn(date_worn)              # must be a real date

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'DELETE FROM "Usage" WHERE outfit_id = %s AND date_worn = %s',
                (outfit_id, date_worn),
            )
            if cursor.rowcount == 0:  # no row matched that date
                raise ValueError("No wear logged on that date")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return "Wear entry deleted"


def get_usage_stats(user_id):
    """Return every outfit the user has as (outfit_name, times_worn, last_worn) rows,
    most worn first. Outfits never worn have times_worn 0 and last_worn None.
    """
    with get_connection() as conn, conn.cursor() as cursor:
        # LEFT JOIN keeps outfits with no Usage rows, so they show up as 0
        cursor.execute(
            'SELECT o.outfit_name, COUNT(u.usage_id), MAX(u.date_worn) '
            'FROM "Outfits" o '
            'JOIN "Closet" c ON c.closet_id = o.closet_id '
            'LEFT JOIN "Usage" u ON u.outfit_id = o.outfit_id '
            'WHERE c.user_id = %s '
            'GROUP BY o.outfit_id, o.outfit_name '
            'ORDER BY COUNT(u.usage_id) DESC, o.outfit_name',
            (user_id,),
        )
        return cursor.fetchall()
