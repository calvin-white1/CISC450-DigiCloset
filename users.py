from db import get_connection

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

ph = PasswordHasher()   


def create_user(userName,password, email):
    email = email.strip().lower()   # normalize: remove spaces, lowercase
    validate_password(password)  # Validate the password
    validate_email(email)  # Validate the email
    validate_username(userName)  # Validate the username

    if(email_exists(email)):
        raise ValueError("Email already exists")
    if(userName_exists(userName)):
        raise ValueError("Username already exists")
    
    hashed_password = ph.hash(password) #hash the password using argon2
    conn = get_connection() #establish a connection to the database
    cursor = conn.cursor() #create a cursor object to execute SQL queries
    cursor.execute('INSERT INTO "Users" ("userName", "password", "email") VALUES (%s, %s, %s)', (userName, hashed_password, email)) #execute an SQL query to insert the new user into the users table
    conn.commit() #commit the changes to the database
    cursor.close() #close the cursor
    conn.close() #close the database connection



def get_user_id(userName):
    conn = get_connection() #establish a connection to the database
    cursor = conn.cursor() #create a cursor object to execute SQL queries
    cursor.execute('SELECT "user_ID" FROM "Users" WHERE "userName" = %s', (userName,))
    user_id = cursor.fetchone() #fetch the first row of the result set
    cursor.close() #close the cursor
    conn.close() #close the database connection
    if user_id: #if a user ID was found, return it; otherwise, return None
        return user_id[0]
    else:
        return None



def get_user(User_ID):
    conn = get_connection() #establish a connection to the database
    cursor = conn.cursor() #create a cursor object to execute SQL queries
    cursor.execute('SELECT "user_ID", "userName", "email" FROM "Users" WHERE "user_ID" = %s', (User_ID,))
    user = cursor.fetchone() #fetch the first row of the result set
    cursor.close() #close the cursor
    conn.close() #close the database connection
    return user

def verify_login(userName, password):
    conn = get_connection() #establish a connection to the database
    cursor = conn.cursor() #create a cursor object to execute SQL queries
    cursor.execute('SELECT "password" FROM "Users" WHERE "userName" = %s', (userName,))
    stored_password = cursor.fetchone() #fetch the first row of the result set
    cursor.close() #close the cursor
    conn.close() #close the database connection
    if stored_password: #if a password was found, verify it; otherwise, return False
        try:
            ph.verify(stored_password[0], password) #verify the provided password against the stored hashed password
            return True
        except VerifyMismatchError:
            return False
    else:
        return False


def email_exists(email):
    email = email.strip().lower()   # match how create_user stores it
    conn = get_connection() #establish a connection to the database
    cursor = conn.cursor() #create a cursor object to execute SQL queries
    cursor.execute('SELECT "email" FROM "Users" WHERE "email" = %s', (email,))
    email_found = cursor.fetchone() #fetch the first row of the result set
    cursor.close() #close the cursor
    conn.close() #close the database connection
    if email_found: #if an email was found, return True; otherwise, return False
        return True
    else:
        return False


def userName_exists(userName):
    conn = get_connection() #establish a connection to the database
    cursor = conn.cursor() #create a cursor object to execute SQL queries
    cursor.execute('SELECT "userName" FROM "Users" WHERE "userName" = %s', (userName,))
    userName_found = cursor.fetchone() #fetch the first row of the result set
    cursor.close() #close the cursor
    conn.close() #close the database connection
    if userName_found: #if a username was found, return True; otherwise, return False
        return True
    else:
        return False



def validate_password(password):
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if not any(char.isdigit() for char in password):
        raise ValueError("Password must contain at least one digit")
    if not any(char.isupper() for char in password):
        raise ValueError("Password must contain at least one uppercase letter")
    if not any(char.islower() for char in password):
        raise ValueError("Password must contain at least one lowercase letter")
    if not any(char in "!@#$%^&*()-_=+[{]}\|;:'\",<.>/?`~" for char in password):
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
        raise ValueError("Username must contain only alphanumeric characters")

