"""usage.py: edit the wear history (Usage table) of a user's outfits.

Logging a wear and viewing history are in outfits.py (log_wear, get_wear_history).
This file adds fixing a logged date. Every function takes user_id first and
checks the user owns the outfit.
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
