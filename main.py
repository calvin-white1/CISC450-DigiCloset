"""main.py: Digi Closet command-line interface.

Run:  python3 main.py
"""
from getpass import getpass

import users
<<<<<<< HEAD

current_user = None  # the logged-in User, or None


def sign_up():
    name = input("Username: ")
    email = input("Email: ")
    pw = getpass("Password: ")  # hidden while typing
    if getpass("Confirm password: ") != pw:
        print("Passwords don't match.")
        return
    try:
        user = users.create_user(name, pw, email)
        print(f"Account created: {user}")
    except ValueError as e:
        print("Error:", e)
=======
import clothing


#users.create_user("userName", "Password1!", "america@stinks.web")
#closets.add_Closet("closet1", users.get_user_id("userName"))
#print(closets.get_closets(users.get_user_id("userName")))
#closets.remove_Closet(10000010)
#clothing.addClothing("clothing_type", "color", "poop and fart" , 10000013 )
>>>>>>> dev_calvin

#users.create_user("deanson", "Password1!", "dean@stinks.web")
#closets.add_Closet("closetDEan", users.get_user_id("deanson"))
#print(closets.get_closets(users.get_user_id("deanson")))
#clothing.deleteClothing(10000000)
#clothing.addClothing("fart", "poop", "yarn", 10000013)
clothing.updateClothing(10000031, "red", "mats", "type?")
print(clothing.getAllClothing(10000006))

def log_in():
    global current_user
    name = input("Username: ")
    pw = getpass("Password: ")
    user = users.verify_login(name, pw)
    if user:
        current_user = user
        print(f"Welcome, {user.username}!")
    else:
        print("Invalid username or password.")


def log_out():
    global current_user
    if current_user:
        print(f"Goodbye, {current_user.username}.")
    current_user = None


def main():
    while True:
        print("\n=== Digi Closet ===")
        if current_user:
            print(f"Logged in as: {current_user.username} (ID {current_user.user_id})")
            print("1. Log out")
            print("0. Quit")
            choice = input("Choose: ").strip()
            if choice == "1":
                log_out()
            elif choice == "0":
                break
            else:
                print("Not an option.")
        else:
            print("Logged in as: nobody")
            print("1. Sign up")
            print("2. Log in")
            print("0. Quit")
            choice = input("Choose: ").strip()
            if choice == "1":
                sign_up()
            elif choice == "2":
                log_in()
            elif choice == "0":
                break
            else:
                print("Not an option.")
    print("Bye!")


if __name__ == "__main__":
    main()