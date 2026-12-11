from db import get_connection
import string

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from psycopg.errors import UniqueViolation


class User:
    def __init__(self, user_id, username, email):
        self.user_id = user_id
        self.username = username
        self.email = email
    def __str__(self):
        return f"User: {self.username} ({self.email})"

    def __repr__(self):
        return f"User(user_id={self.user_id}, username={self.username!r}, email={self.email!r})"

ph = PasswordHasher()   


def create_user(userName, password, email):
    """Create a new user, store a hashed password, and return a User object.

    Raises ValueError if any input is invalid or the email/username is taken.
    """
    # Normalize input so " Bob@Email.com " and "bob@email.com" count as the same
    email = email.strip().lower()
    userName = userName.strip()

    # Validate input before touching the database (each raises ValueError on failure)
    validate_password(password)
    validate_email(email)
    validate_username(userName)

    # Check for duplicates to give a friendly error message.
    # Note: UNIQUE constraints in the schema are the real guarantee against duplicates.
    if email_exists(email):
        raise ValueError("Email already exists")
    if userName_exists(userName):
        raise ValueError("Username already exists")

    # Hash the password with Argon2 (never store plain-text passwords)
    hashed_password = ph.hash(password)

    conn = get_connection()  # open a connection to the Postgres database
    try:
        # 'with' closes the cursor automatically when the block ends
        with conn.cursor() as cursor:
            # Insert the user; RETURNING gives back the auto-generated ID
            cursor.execute(
                'INSERT INTO "Users" (username, password, email) '
                'VALUES (%s, %s, %s) RETURNING user_id',
                (userName, hashed_password, email),  # parameterized to prevent SQL injection
            )
            user_id = cursor.fetchone()[0]  # grab the new user's ID from the result
        conn.commit()  # save the insert permanently
    except UniqueViolation as e:
        # Someone else took this username/email between our check and the insert
        conn.rollback()
        if "email" in (e.diag.constraint_name or ""):
            raise ValueError("Email already exists") from None
        raise ValueError("Username already exists") from None
    except Exception:
        conn.rollback()  # undo the partial transaction if anything failed
        raise  # re-raise so the caller still sees the error
    finally:
        conn.close()  # always close the connection, success or failure

    # Return a User object (the password hash stays out of it)
    return User(user_id, userName, email)



def get_user_id(userName):
    """Return the user_ID for a username, or None if it doesn't exist."""
    userName = userName.strip()
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute('SELECT user_id FROM "Users" WHERE username = %s', (userName,))
        row = cursor.fetchone()
    return row[0] if row else None



def get_user(user_id):
    """Return a User object for a user_ID, or None if it doesn't exist."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT user_id, username, email FROM "Users" WHERE user_id = %s',
            (user_id,),
        )
        row = cursor.fetchone()
    return User(*row) if row else None

def verify_login(userName, password):
    """Return the User if the username/password are correct, otherwise None."""
    userName = userName.strip()
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT user_id, username, email, password FROM "Users" '
            'WHERE username = %s',
            (userName,),
        )
        row = cursor.fetchone()

    if row is None:
        return None

    user_id, username, email, stored_hash = row
    try:
        ph.verify(stored_hash, password)
    except VerifyMismatchError:
        return None
    return User(user_id, username, email)


def email_exists(email):
    """Return True if a user already has this email (case-insensitive)."""
    email = email.strip().lower()  # match how create_user stores it
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute('SELECT 1 FROM "Users" WHERE email = %s', (email,))
        return cursor.fetchone() is not None


def userName_exists(userName):
    """Return True if this username is already taken."""
    userName = userName.strip()
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute('SELECT 1 FROM "Users" WHERE username = %s', (userName,))
        return cursor.fetchone() is not None



def validate_password(password):
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if len(password) > 64:
        raise ValueError("Password must be 64 characters or fewer")
    if not any(char.isdigit() for char in password):
        raise ValueError("Password must contain at least one digit")
    if not any(char.isupper() for char in password):
        raise ValueError("Password must contain at least one uppercase letter")
    if not any(char.islower() for char in password):
        raise ValueError("Password must contain at least one lowercase letter")
    if not any(char in string.punctuation for char in password):
        raise ValueError("Password must contain at least one special character")




def validate_email(email):
    email = email.strip().lower()
    if not email:
        raise ValueError("Email cannot be empty")
    if email.count("@") != 1 or " " in email:
        raise ValueError("Invalid email format")
    local, domain = email.split("@")
    if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        raise ValueError("Invalid email format")


def validate_username(userName):
    if not userName:
        raise ValueError("Username cannot be empty")
    if len(userName) < 5 or len(userName) > 20:
        raise ValueError("Username must be at least 5 characters long and no more than 20")
    if not userName.isalnum():
        raise ValueError("Username must contain only letters and numbers")
