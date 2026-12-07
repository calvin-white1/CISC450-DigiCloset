from getpass import getpass
import users

current_user = None   # the logged-in User, or None

while True:
    print("\n=== Digi Closet: User Test Menu ===")
    print("Logged in as:", current_user if current_user else "nobody")
    print("1. Sign up")
    print("2. Log in")
    print("3. Look up a user by username")
    print("4. Check if an email is taken")
    print("5. Log out")
    print("0. Quit")
    choice = input("Choose: ").strip()

    if choice == "1":
        name = input("Username: ")
        email = input("Email: ")
        pw = getpass("Password: ")              # typing is hidden
        if getpass("Confirm password: ") != pw:
            print("Passwords don't match.")
            continue
        try:
            new_user = users.create_user(name, pw, email)
            print("Account created:", repr(new_user))
        except ValueError as e:
            print("Error:", e)

    elif choice == "2":
        name = input("Username: ")
        pw = getpass("Password: ")
        user = users.verify_login(name, pw)
        if user:
            current_user = user
            print(f"Welcome, {user.username}!")
        else:
            print("Invalid username or password.")

    elif choice == "3":
        user_id = users.get_user_id(input("Username: "))
        print(repr(users.get_user(user_id)) if user_id else "No user with that name.")

    elif choice == "4":
        print("Taken" if users.email_exists(input("Email: ")) else "Available")

    elif choice == "5":
        current_user = None
        print("Logged out.")

    elif choice == "0":
        break

    else:
        print("Not an option.")