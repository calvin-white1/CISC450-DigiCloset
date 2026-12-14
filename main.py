"""main.py: Digi Closet command-line interface.

Run:  python main.py
"""
from datetime import date
from getpass import getpass

import closets
import clothing
import db
import images
import outfits
import usage
import users

current_user = None  # the logged-in User, or None

# Errors the backend raises with a friendly message. We print them instead of crashing.
#   ValueError         = bad input, not found, already exists...
#   db.DatabaseError   = the database can't be reached
#   images.StorageError = the picture storage can't be reached
ERRORS = (ValueError, db.DatabaseError, images.StorageError)


# ---------- Helpers ----------

def ask_int(prompt):
    """Ask for a whole number (like an ID). Returns None if the input isn't one."""
    text = input(prompt).strip()
    if text.isdigit():
        return int(text)
    print("Please type a number.")
    return None


def ask_date(prompt):
    """Ask for a date as YYYY-MM-DD. Blank means today. Returns None if it isn't a valid date."""
    text = input(prompt + " (YYYY-MM-DD, blank for today): ").strip()
    if text == "":
        return date.today()
    try:
        return date.fromisoformat(text)
    except ValueError:
        print("That isn't a valid date. Use YYYY-MM-DD, for example 2026-12-14.")
        return None


def ask_yes(prompt):
    """Ask a yes/no question. Returns True only for y."""
    return input(prompt + " (y/n): ").strip().lower() == "y"


def print_clothing(rows):
    """Print clothing rows: (clothing_id, type, color, material, ...)."""
    if not rows:
        print("No clothing here yet.")
    for row in rows:
        print(f"{row[0]}: {row[2]} {row[1]} ({row[3]})")


# ---------- Signed-out screens ----------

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
    except ERRORS as e:
        print("Error:", e)


def log_in():
    global current_user
    name = input("Username: ")
    pw = getpass("Password: ")
    try:
        user = users.verify_login(name, pw)
    except ERRORS as e:
        print("Error:", e)
        return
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


# ---------- Closets ----------

def show_closets(user_id):
    try:
        found = closets.getClosets(user_id)
    except ERRORS as e:
        print("Error:", e)
        return
    if not found:
        print("You have no closets.")
    for closet in found:
        print(closet)


def show_clothing_in_closet(user_id):
    # getClothingInCloset is being written by Calvin. This works as soon as it exists.
    if not hasattr(clothing, "getClothingInCloset"):
        print("Coming soon: viewing one closet's clothing.")
        return
    closet_id = ask_int("Closet ID: ")
    if closet_id is None:
        return
    try:
        print_clothing(clothing.getClothingInCloset(user_id, closet_id))
    except ERRORS as e:
        print("Error:", e)


def add_closet(user_id):
    name = input("New closet name: ")
    try:
        closet = closets.addCloset(name, user_id)  # closets.py takes user_id LAST
        print(f"Created {closet}")
    except ERRORS as e:
        print("Error:", e)


def rename_closet(user_id):
    closet_id = ask_int("Closet ID to rename: ")
    if closet_id is None:
        return
    name = input("New name: ")
    try:
        print(closets.updateCloset(name, closet_id, user_id))
    except ERRORS as e:
        print("Error:", e)


def delete_closet(user_id):
    closet_id = ask_int("Closet ID to delete: ")
    if closet_id is None:
        return
    print("Its clothing moves to your Default closet. Its outfits and their wear history are deleted.")
    if not ask_yes("Are you sure?"):
        return
    try:
        print(closets.removeCloset(closet_id, user_id))
    except ERRORS as e:
        print("Error:", e)


def closet_menu(user_id):
    while True:
        print("\n--- Closets ---")
        print("1. View my closets")
        print("2. View clothing in a closet")
        print("3. Add a closet")
        print("4. Rename a closet")
        print("5. Delete a closet")
        print("0. Back")
        choice = input("Choose: ").strip()
        if choice == "1":
            show_closets(user_id)
        elif choice == "2":
            show_clothing_in_closet(user_id)
        elif choice == "3":
            add_closet(user_id)
        elif choice == "4":
            rename_closet(user_id)
        elif choice == "5":
            delete_closet(user_id)
        elif choice == "0":
            return
        else:
            print("Not an option.")


# ---------- Clothing ----------

def show_all_clothing(user_id):
    try:
        print_clothing(clothing.getAllClothing(user_id))
    except ERRORS as e:
        print("Error:", e)


def add_clothing(user_id):
    show_closets(user_id)
    closet_id = ask_int("Closet ID to add it to: ")
    if closet_id is None:
        return
    kind = input("Type (shirt, pants...): ")
    color = input("Color: ")
    material = input("Material: ")
    try:
        new_id = clothing.addClothing(user_id, kind, color, material, closet_id)
    except ERRORS as e:
        print("Error:", e)
        return
    print(f"Added item {new_id}. It is also in your Default closet.")
    if ask_yes("Add a picture now?"):
        add_picture(user_id, new_id)


def edit_clothing(user_id):
    clothing_id = ask_int("Clothing ID to edit: ")
    if clothing_id is None:
        return
    kind = input("New type: ")
    color = input("New color: ")
    material = input("New material: ")
    try:
        print(clothing.updateClothing(user_id, clothing_id, kind, color, material))
    except ERRORS as e:
        print("Error:", e)


def copy_to_closet(user_id):
    clothing_id = ask_int("Clothing ID: ")
    if clothing_id is None:
        return
    closet_id = ask_int("Closet ID to also put it in: ")
    if closet_id is None:
        return
    try:
        print(clothing.addToCloset(user_id, clothing_id, closet_id))
    except ERRORS as e:
        print("Error:", e)


def remove_from_closet(user_id):
    clothing_id = ask_int("Clothing ID: ")
    if clothing_id is None:
        return
    closet_id = ask_int("Closet ID to remove it from: ")
    if closet_id is None:
        return
    try:
        if closet_id == closets.getClosetID(user_id):
            # Removing from the Default closet deletes the item everywhere
            print("This is your Default closet: the item will be deleted from ALL closets and outfits.")
            if not ask_yes("Are you sure?"):
                return
            delete_picture_if_any(user_id, clothing_id)  # must happen first, while the item still exists
        print(clothing.deleteClothing(user_id, clothing_id, closet_id))
    except ERRORS as e:
        print("Error:", e)


def clothing_menu(user_id):
    while True:
        print("\n--- Clothing ---")
        print("1. View all my clothing")
        print("2. Add clothing")
        print("3. Edit clothing")
        print("4. Put an item in another closet")
        print("5. Remove an item from a closet")
        print("6. Pictures")
        print("0. Back")
        choice = input("Choose: ").strip()
        if choice == "1":
            show_all_clothing(user_id)
        elif choice == "2":
            add_clothing(user_id)
        elif choice == "3":
            edit_clothing(user_id)
        elif choice == "4":
            copy_to_closet(user_id)
        elif choice == "5":
            remove_from_closet(user_id)
        elif choice == "6":
            picture_menu(user_id)
        elif choice == "0":
            return
        else:
            print("Not an option.")


# ---------- Pictures ----------

def add_picture(user_id, clothing_id):
    print("Pick a picture in the window that opens.")
    try:
        path = images.choose_image_file()
    except ValueError:
        # The file window can't open on this computer, so ask for the path instead
        path = input("Image file path (you can drag the file here): ")
    if not path:
        print("No picture chosen.")
        return
    try:
        print(images.add_image(user_id, clothing_id, path))
    except ERRORS as e:
        print("Error:", e)


def view_picture(user_id, clothing_id):
    try:
        path = images.open_image(user_id, clothing_id)
        print(f"Opened {path}")
    except ERRORS as e:
        print("Error:", e)


def delete_picture(user_id, clothing_id):
    try:
        print(images.delete_image(user_id, clothing_id))
    except ERRORS as e:
        print("Error:", e)


def delete_picture_if_any(user_id, clothing_id):
    """Delete an item's picture if it has one. Used right before deleting the item itself."""
    try:
        if images.has_image(user_id, clothing_id):
            images.delete_image(user_id, clothing_id)
    except ERRORS:
        pass  # no picture, or storage is down: the item can still be deleted


def picture_menu(user_id):
    clothing_id = ask_int("Clothing ID: ")
    if clothing_id is None:
        return
    while True:
        print(f"\n--- Pictures for item {clothing_id} ---")
        print("1. Add or replace picture")
        print("2. View picture")
        print("3. Delete picture")
        print("0. Back")
        choice = input("Choose: ").strip()
        if choice == "1":
            add_picture(user_id, clothing_id)
        elif choice == "2":
            view_picture(user_id, clothing_id)
        elif choice == "3":
            delete_picture(user_id, clothing_id)
        elif choice == "0":
            return
        else:
            print("Not an option.")


# ---------- Outfits ----------

def show_outfits(user_id):
    try:
        found = outfits.get_outfits(user_id)
    except ERRORS as e:
        print("Error:", e)
        return
    if not found:
        print("You have no outfits yet.")
    for outfit in found:
        print(f"{outfit} (closet {outfit.closet_id})")


def show_one_outfit(user_id):
    outfit_id = ask_int("Outfit ID: ")
    if outfit_id is None:
        return
    try:
        outfit = outfits.get_outfit(user_id, outfit_id)
    except ERRORS as e:
        print("Error:", e)
        return
    if outfit is None:  # get_outfit returns None if the outfit isn't the user's
        print("Error: Outfit does not exist")
        return
    print(outfit.describe())


def create_outfit(user_id):
    show_closets(user_id)
    closet_id = ask_int("Closet ID for the outfit: ")
    if closet_id is None:
        return
    name = input("Outfit name: ")
    try:
        outfit = outfits.create_outfit(user_id, closet_id, name)
        print(f"Created {outfit}")
    except ERRORS as e:
        print("Error:", e)


def rename_outfit(user_id):
    outfit_id = ask_int("Outfit ID to rename: ")
    if outfit_id is None:
        return
    name = input("New name: ")
    try:
        print(outfits.rename_outfit(user_id, outfit_id, name))
    except ERRORS as e:
        print("Error:", e)


def delete_outfit(user_id):
    outfit_id = ask_int("Outfit ID to delete: ")
    if outfit_id is None:
        return
    if not ask_yes("This also deletes its wear history. Are you sure?"):
        return
    try:
        print(outfits.delete_outfit(user_id, outfit_id))
    except ERRORS as e:
        print("Error:", e)


def add_to_outfit(user_id):
    outfit_id = ask_int("Outfit ID: ")
    if outfit_id is None:
        return
    print("The item must be in the same closet as the outfit.")
    clothing_id = ask_int("Clothing ID to add: ")
    if clothing_id is None:
        return
    try:
        print(outfits.add_item(user_id, outfit_id, clothing_id))
    except ERRORS as e:
        print("Error:", e)


def remove_from_outfit(user_id):
    outfit_id = ask_int("Outfit ID: ")
    if outfit_id is None:
        return
    clothing_id = ask_int("Clothing ID to remove: ")
    if clothing_id is None:
        return
    try:
        print(outfits.remove_item(user_id, outfit_id, clothing_id))
    except ERRORS as e:
        print("Error:", e)


def outfit_menu(user_id):
    while True:
        print("\n--- Outfits ---")
        print("1. View my outfits")
        print("2. View one outfit's items")
        print("3. Create an outfit")
        print("4. Rename an outfit")
        print("5. Delete an outfit")
        print("6. Add an item to an outfit")
        print("7. Remove an item from an outfit")
        print("0. Back")
        choice = input("Choose: ").strip()
        if choice == "1":
            show_outfits(user_id)
        elif choice == "2":
            show_one_outfit(user_id)
        elif choice == "3":
            create_outfit(user_id)
        elif choice == "4":
            rename_outfit(user_id)
        elif choice == "5":
            delete_outfit(user_id)
        elif choice == "6":
            add_to_outfit(user_id)
        elif choice == "7":
            remove_from_outfit(user_id)
        elif choice == "0":
            return
        else:
            print("Not an option.")


# ---------- Wear history ----------

def log_wear(user_id):
    outfit_id = ask_int("Outfit ID: ")
    if outfit_id is None:
        return
    worn = ask_date("Date worn")
    if worn is None:
        return
    try:
        usage_id = outfits.log_wear(user_id, outfit_id, worn)
        print(f"Logged (entry {usage_id})")
    except ERRORS as e:
        print("Error:", e)


def show_wear_history(user_id):
    outfit_id = ask_int("Outfit ID: ")
    if outfit_id is None:
        return
    try:
        dates = outfits.get_wear_history(user_id, outfit_id)
    except ERRORS as e:
        print("Error:", e)
        return
    if not dates:
        print("Never worn.")
        return
    print(f"Worn {len(dates)} time(s):")
    for worn in dates:
        print(f"  {worn}")


def change_wear_date(user_id):
    outfit_id = ask_int("Outfit ID: ")
    if outfit_id is None:
        return
    old = ask_date("Date to change")
    if old is None:
        return
    new = ask_date("New date")
    if new is None:
        return
    try:
        print(usage.update_wear(user_id, outfit_id, old, new))
    except ERRORS as e:
        print("Error:", e)


def delete_wear_date(user_id):
    # delete_wear is being written by Dean. This works as soon as it exists.
    if not hasattr(usage, "delete_wear"):
        print("Coming soon: deleting a logged date.")
        return
    outfit_id = ask_int("Outfit ID: ")
    if outfit_id is None:
        return
    worn = ask_date("Date to delete")
    if worn is None:
        return
    try:
        print(usage.delete_wear(user_id, outfit_id, worn))
    except ERRORS as e:
        print("Error:", e)


def show_usage_stats(user_id):
    try:
        rows = usage.get_usage_stats(user_id)
    except ERRORS as e:
        print("Error:", e)
        return
    if not rows:
        print("You have no outfits yet.")
    for name, times, last in rows:
        if times == 0:
            print(f"{name}: never worn")
        else:
            print(f"{name}: worn {times} time(s), last on {last}")


def wear_menu(user_id):
    while True:
        print("\n--- Wear history ---")
        print("1. Log that I wore an outfit")
        print("2. View an outfit's wear history")
        print("3. Change a logged date")
        print("4. Delete a logged date")
        print("5. Most worn outfits")
        print("0. Back")
        choice = input("Choose: ").strip()
        if choice == "1":
            log_wear(user_id)
        elif choice == "2":
            show_wear_history(user_id)
        elif choice == "3":
            change_wear_date(user_id)
        elif choice == "4":
            delete_wear_date(user_id)
        elif choice == "5":
            show_usage_stats(user_id)
        elif choice == "0":
            return
        else:
            print("Not an option.")


# ---------- Account ----------

def change_password(user_id):
    old = getpass("Current password: ")
    new = getpass("New password: ")
    if getpass("Confirm new password: ") != new:
        print("Passwords don't match.")
        return
    try:
        print(users.update_password(user_id, old, new))
    except ERRORS as e:
        print("Error:", e)


def change_email(user_id):
    global current_user
    new_email = input("New email: ")
    try:
        print(users.update_email(user_id, new_email))
        current_user = users.get_user(user_id)  # reload so "View my account" shows the new email
    except ERRORS as e:
        print("Error:", e)


def delete_account(user_id):
    """Returns True if the account was deleted."""
    print("This deletes your account, closets, clothing, outfits and wear history. It cannot be undone.")
    pw = getpass("Type your password to confirm: ")
    try:
        if not users.verify_login(current_user.username, pw):
            print("Error: Incorrect password")
            return False
        # Delete the pictures first: once the account is gone they can't be matched to it
        for row in clothing.getAllClothing(user_id):
            delete_picture_if_any(user_id, row[0])
        print(users.delete_user(user_id, pw))
        return True
    except ERRORS as e:
        print("Error:", e)
        return False


def account_menu(user_id):
    """Returns True if the account was deleted (so the caller logs out)."""
    while True:
        print("\n--- Account ---")
        print("1. View my account")
        print("2. Change password")
        print("3. Change email")
        print("4. Delete my account")
        print("0. Back")
        choice = input("Choose: ").strip()
        if choice == "1":
            print(current_user)
        elif choice == "2":
            change_password(user_id)
        elif choice == "3":
            change_email(user_id)
        elif choice == "4":
            if delete_account(user_id):
                return True
        elif choice == "0":
            return False
        else:
            print("Not an option.")


# ---------- Main loop ----------

def user_menu():
    """The menu after logging in. Returns False when the user picks Quit."""
    user_id = current_user.user_id
    print(f"\n=== Digi Closet: {current_user.username} ===")
    print("1. Closets")
    print("2. Clothing")
    print("3. Outfits")
    print("4. Wear history")
    print("5. Account")
    print("6. Log out")
    print("0. Quit")
    choice = input("Choose: ").strip()
    if choice == "1":
        closet_menu(user_id)
    elif choice == "2":
        clothing_menu(user_id)
    elif choice == "3":
        outfit_menu(user_id)
    elif choice == "4":
        wear_menu(user_id)
    elif choice == "5":
        if account_menu(user_id):
            log_out()  # the account was deleted
    elif choice == "6":
        log_out()
    elif choice == "0":
        return False
    else:
        print("Not an option.")
    return True


def main():
    while True:
        if current_user:
            if not user_menu():
                break
        else:
            print("\n=== Digi Closet ===")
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
    # Loading screen: test the database before showing any menu
    if db.startup_check():
        main()
    else:
        print("Digi Closet can't start without the database. Fix the problem above and try again.")
