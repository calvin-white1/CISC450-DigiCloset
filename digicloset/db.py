"""db.py: opens connections to the Digi Closet database on Neon.

Every module calls get_connection(). If the database can't be reached, it raises
DatabaseError with a plain-English reason instead of a raw psycopg error.
"""
import itertools
import os
import sys
import threading
import time

import psycopg
from dotenv import load_dotenv

# Read DATABASE_URL and the picture storage keys from the .env file in the project folder
# (one folder up from this file).
# override=True: the .env values win over any AWS_... or DATABASE_URL settings already on
# the computer (for example someone's own AWS account), so the app always uses our database.
PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_FOLDER, ".env"), override=True)
url = os.getenv("DATABASE_URL")

CONNECT_TIMEOUT = 15  # seconds; Neon can take a few seconds to wake up from sleep


class DatabaseError(Exception):
    """The database can't be reached. The message says why, in plain English."""


def _explain(error):
    """Turn a psycopg connection error into a reason the user can act on."""
    text = str(error).lower()
    if "password authentication failed" in text:
        return "The database rejected the username or password in DATABASE_URL. Check your .env file."
    if "could not translate host name" in text or "getaddrinfo" in text or "name or service not known" in text:
        return "Can't find the database server. Check your internet connection and the host in DATABASE_URL."
    if "timeout" in text or "timed out" in text:
        return "The database took too long to answer. Check your internet connection and try again."
    if "does not exist" in text:
        return "The database named in DATABASE_URL doesn't exist. Check your .env file."
    return "Can't connect to the database. Check your internet connection and your .env file."


def get_connection():
    """Open and return a new database connection.

    Raises DatabaseError if DATABASE_URL isn't set or the database can't be reached.
    """
    if not url:
        raise DatabaseError(
            "DATABASE_URL is not set. Create a .env file in the project folder "
            "with DATABASE_URL=<your Neon connection string> (see README)."
        )
    try:
        return psycopg.connect(url, connect_timeout=CONNECT_TIMEOUT)
    except psycopg.OperationalError as e:
        raise DatabaseError(_explain(e)) from None


def startup_check():
    """Show a loading spinner while testing the database connection at boot.

    Returns True if the database answered, or False after printing why it didn't.
    """
    done = threading.Event()

    def spin():
        # Redraw the same line (\r) with the next spinner frame until done is set
        for frame in itertools.cycle("|/-\\"):
            if done.is_set():
                break
            sys.stdout.write(f"\rConnecting to the Digi Closet database... {frame}")
            sys.stdout.flush()
            time.sleep(0.1)

    spinner = threading.Thread(target=spin, daemon=True)
    spinner.start()
    try:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")  # cheapest possible query: proves the database answers
        ok, message = True, "Connected."
    except DatabaseError as e:
        ok, message = False, f"Could not connect.\n{e}"
    finally:
        done.set()
        spinner.join()

    sys.stdout.write("\rConnecting to the Digi Closet database... " + message + "\n")
    sys.stdout.flush()
    return ok
