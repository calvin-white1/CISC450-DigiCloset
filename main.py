import time
import users
from db import get_connection

def expect_error(label, fn):
    """Run fn and print PASS if it raises ValueError, FAIL if it doesn't."""
    try:
        fn()
        print(f"FAIL  {label}: no error raised")
    except ValueError as e:
        print(f"PASS  {label}: {e}")

# Unique test data each run (so reruns don't hit "already exists")
stamp = str(int(time.time()))[-6:]
name = f"test{stamp}"
email = f"test{stamp}@example.edu"
pw = "Passw0rd!"

print("\n--- create_user ---")
user = users.create_user(f"  {name}  ", pw, f"  TEST{stamp}@Example.EDU ")
print("PASS  created:", repr(user))
print("PASS  email lowercased" if user.email == email else "FAIL  email not normalized")

print("\n--- validation ---")
expect_error("short username",     lambda: users.create_user("abc", pw, "a@x.edu"))
expect_error("username w/ symbol", lambda: users.create_user("bob_smith", pw, "b@x.edu"))
expect_error("bad email",          lambda: users.create_user("validname1", pw, "bobx.edu"))
expect_error("short password",     lambda: users.create_user("validname1", "Pw1!", "b@x.edu"))
expect_error("no uppercase",       lambda: users.create_user("validname1", "passw0rd!", "b@x.edu"))
expect_error("no digit",           lambda: users.create_user("validname1", "Password!", "b@x.edu"))
expect_error("no symbol",          lambda: users.create_user("validname1", "Passw0rd", "b@x.edu"))

print("\n--- duplicates ---")
expect_error("duplicate email (caps)", lambda: users.create_user("othername1", pw, email.upper()))
expect_error("duplicate username",     lambda: users.create_user(name, pw, "new@x.edu"))

print("\n--- lookups ---")
print("PASS  get_user_id" if users.get_user_id(name) == user.user_id else "FAIL  get_user_id")
print("PASS  get_user_id (missing)" if users.get_user_id("nobody999") is None else "FAIL  missing user")
print("PASS  get_user:", users.get_user(user.user_id))
print("PASS  email_exists" if users.email_exists(email) else "FAIL  email_exists")
print("PASS  userName_exists" if users.userName_exists(name) else "FAIL  userName_exists")

print("\n--- verify_login ---")
print("PASS  correct password" if users.verify_login(name, pw) else "FAIL  correct password rejected")
print("PASS  wrong password" if users.verify_login(name, "WrongPass1!") is None else "FAIL  wrong password accepted")
print("PASS  unknown user" if users.verify_login("ghost12345", pw) is None else "FAIL  unknown user accepted")

print("\n--- password stored as hash ---")
with get_connection() as conn:
    stored = conn.execute('SELECT "password" FROM "Users" WHERE "user_ID" = %s',
                          (user.user_id,)).fetchone()[0]
print("PASS  hashed" if stored.startswith("$argon2id$") and pw not in stored else "FAIL  not hashed")

# Clean up the test user
with get_connection() as conn:
    conn.execute('DELETE FROM "Users" WHERE "user_ID" = %s', (user.user_id,))
print("\nCleaned up test user", name)