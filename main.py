"""main.py: Digi Closet command-line interface.

Run:  python main.py

The user never types an ID. Whenever they need to pick a closet, item, outfit
or date, the app shows a numbered list and they type the number next to it.
"""
import subprocess
import sys
from datetime import date
from getpass import getpass

from digicloset import closets
from digicloset import clothing
from digicloset import db
from digicloset import images
from digicloset import outfits
from digicloset import usage
from digicloset import users

current_user = None  # the logged-in User, or None

# Errors the backend raises with a friendly message. We print them instead of crashing.
#   ValueError         = bad input, not found, already exists...
#   db.DatabaseError   = the database can't be reached
#   images.StorageError = the picture storage can't be reached
ERRORS = (ValueError, db.DatabaseError, images.StorageError)


# ---------- Helpers ----------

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


def choose(labels, prompt):
    """Show a numbered list and let the user pick one.

    labels = the text for each choice, in order.
    Returns the position of the choice (0 for the first one), or None if the
    user cancels, types something that isn't on the list, or the list is empty.
    """
    if not labels:
        print("There is nothing to choose from yet.")
        return None
    print(prompt)
    number = 1
    for label in labels:
        print(f"  {number}. {label}")
        number += 1
    print("  0. Cancel")
    text = input("Choose: ").strip()
    if text.isdigit() and 1 <= int(text) <= len(labels):
        return int(text) - 1
    if text != "0":
        print("Not an option.")
    return None


def ask_new_password(prompt):
    """Ask for a new password until it follows the rules and is typed the same twice.

    getpass hides the password while typing. Returns the password, or None if the
    user leaves it blank to cancel.
    """
    print("Passwords need 8 to 12 characters with an uppercase letter, a lowercase letter,")
    print("a number and a special character (like !).")
    while True:
        pw = getpass(prompt + " (blank to cancel): ")
        if pw == "":
            print("Cancelled.")
            return None
        try:
            users.validate_password(pw)  # the same check users.py uses when saving
        except ValueError as e:
            print("Error:", e)
            print("Please try again.")
            continue
        if getpass("Confirm password: ") != pw:
            print("Passwords don't match. Please try again.")
            continue
        return pw


def ask_current_password(prompt):
    """Ask for the logged-in user's password until it's right.

    Used before changing the password or deleting the account.
    Returns the password, or None if the user leaves it blank to cancel.
    """
    while True:
        pw = getpass(prompt + " (blank to cancel): ")
        if pw == "":
            print("Cancelled.")
            return None
        try:
            if users.verify_login(current_user.username, pw):
                return pw
        except ERRORS as e:
            print("Error:", e)
            return None
        print("Incorrect password. Please try again.")


def clothing_label(row):
    """How one clothing row is shown, e.g. 'black shirt (cotton)'.
    row = (clothing_id, type, color, material, ...)"""
    return f"{row[2]} {row[1]} ({row[3]})"


def closet_label(closet):
    """How one closet is shown, e.g. 'Gymbag - 3 items' or 'Default (all your clothing)'."""
    label = closet.closetName
    if hasattr(closet, "item_count"):  # item counts come from Calvin's update to closets.py
        label += f" - {closet.item_count} items"
    if closet.is_default:
        label += " (all your clothing)"
    return label


def print_clothing(rows):
    """Print clothing rows as a bulleted list."""
    if not rows:
        print("No clothing here yet.")
    for row in rows:
        print("  - " + clothing_label(row))


def get_closet_clothing(user_id, closet_id):
    """The clothing in one closet. Until Calvin's getClothingInCloset is merged,
    this falls back to all of the user's clothing."""
    if hasattr(clothing, "getClothingInCloset"):
        return clothing.getClothingInCloset(user_id, closet_id)
    return clothing.getAllClothing(user_id)


# ---------- Pick lists: show a list, return what the user picked (or None) ----------

def pick_closet(user_id, prompt):
    """Returns the picked closet's ID, or None."""
    try:
        found = closets.getClosets(user_id)
    except ERRORS as e:
        print("Error:", e)
        return None
    labels = []
    for closet in found:
        labels.append(closet_label(closet))
    picked = choose(labels, prompt)
    if picked is None:
        return None
    return found[picked].closet_id


def pick_clothing(rows, prompt):
    """rows = clothing rows to choose from. Returns the picked row, or None."""
    labels = []
    for row in rows:
        labels.append(clothing_label(row))
    picked = choose(labels, prompt)
    if picked is None:
        return None
    return rows[picked]


def pick_any_clothing(user_id, prompt):
    """Pick from all of the user's clothing. Returns the picked row, or None."""
    try:
        rows = clothing.getAllClothing(user_id)
    except ERRORS as e:
        print("Error:", e)
        return None
    return pick_clothing(rows, prompt)


def closet_names(user_id):
    """A dictionary of closet ID -> closet name, used to show which closet an outfit is in."""
    names = {}
    for closet in closets.getClosets(user_id):
        names[closet.closet_id] = closet.closetName
    return names


def outfit_label(outfit, names):
    """How one outfit is shown, e.g. 'Gym day (in Gymbag) - 3 items'."""
    return f"{outfit.name} (in {names.get(outfit.closet_id, 'a closet')}) - {outfit.item_count()} items"


def pick_outfit(user_id, prompt):
    """Returns the picked Outfit object (it includes its items), or None."""
    try:
        found = outfits.get_outfits(user_id)
        names = closet_names(user_id)
    except ERRORS as e:
        print("Error:", e)
        return None
    labels = []
    for outfit in found:
        labels.append(outfit_label(outfit, names))
    picked = choose(labels, prompt)
    if picked is None:
        return None
    return found[picked]


def pick_wear_date(user_id, outfit_id, prompt):
    """Pick one of the dates an outfit was worn. Returns the date, or None."""
    try:
        dates = outfits.get_wear_history(user_id, outfit_id)
    except ERRORS as e:
        print("Error:", e)
        return None
    labels = []
    for worn in dates:
        labels.append(str(worn))
    picked = choose(labels, prompt)
    if picked is None:
        return None
    return dates[picked]


# ---------- Signed-out screens ----------

def sign_up():
    name = input("Username: ")
    email = input("Email: ")
    pw = ask_new_password("Password")
    if pw is None:
        return
    try:
        user = users.create_user(name, pw, email)
        print(f"Account created: {user}")
    except ERRORS as e:
        print("Error:", e)


def log_in():
    global current_user
    name = input("Username: ")
    while True:  # keep asking until the password is right, or the user leaves it blank
        pw = getpass("Password (blank to go back): ")
        if pw == "":
            return
        try:
            user = users.verify_login(name, pw)
        except ERRORS as e:
            print("Error:", e)
            return
        if user:
            current_user = user
            print(f"Welcome, {user.username}!")
            return
        # Don't say which one was wrong, so no one can find out which usernames exist
        print("Invalid username or password. Please try again.")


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
        print("  - " + closet_label(closet))


def show_clothing_in_closet(user_id):
    # getClothingInCloset is being written by Calvin. This works as soon as it exists.
    if not hasattr(clothing, "getClothingInCloset"):
        print("Coming soon: viewing one closet's clothing.")
        return
    closet_id = pick_closet(user_id, "Which closet?")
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
        print(f"Created closet {closet.closetName}")
    except ERRORS as e:
        print("Error:", e)


def rename_closet(user_id):
    closet_id = pick_closet(user_id, "Which closet do you want to rename?")
    if closet_id is None:
        return
    name = input("New name: ")
    try:
        print(closets.updateCloset(name, closet_id, user_id))
    except ERRORS as e:
        print("Error:", e)


def delete_closet(user_id):
    closet_id = pick_closet(user_id, "Which closet do you want to delete?")
    if closet_id is None:
        return
    print("Its clothing stays in your Default closet. Its outfits and their wear history are deleted.")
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
    closet_id = pick_closet(user_id, "Which closet should it go in?")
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
    print(f"Added {color} {kind}. It is also in your Default closet.")
    if ask_yes("Add a picture now?"):
        add_picture(user_id, new_id)


def edit_clothing(user_id):
    row = pick_any_clothing(user_id, "Which item do you want to edit?")
    if row is None:
        return
    print("Press Enter to keep the current value.")
    kind = input(f"Type [{row[1]}]: ").strip() or row[1]
    color = input(f"Color [{row[2]}]: ").strip() or row[2]
    material = input(f"Material [{row[3]}]: ").strip() or row[3]
    try:
        print(clothing.updateClothing(user_id, row[0], kind, color, material))
    except ERRORS as e:
        print("Error:", e)


def copy_to_closet(user_id):
    row = pick_any_clothing(user_id, "Which item?")
    if row is None:
        return
    closet_id = pick_closet(user_id, "Which closet should it also go in?")
    if closet_id is None:
        return
    try:
        print(clothing.addToCloset(user_id, row[0], closet_id))
    except ERRORS as e:
        print("Error:", e)


def remove_from_closet(user_id):
    closet_id = pick_closet(user_id, "Remove an item from which closet?")
    if closet_id is None:
        return
    try:
        rows = get_closet_clothing(user_id, closet_id)
    except ERRORS as e:
        print("Error:", e)
        return
    row = pick_clothing(rows, "Which item?")
    if row is None:
        return
    try:
        if closet_id == closets.getClosetID(user_id):
            # Removing from the Default closet deletes the item everywhere
            print("This is your Default closet: the item will be deleted from ALL closets and outfits.")
            if not ask_yes("Are you sure?"):
                return
            delete_picture_if_any(user_id, row[0])  # must happen first, while the item still exists
        print(clothing.deleteClothing(user_id, row[0], closet_id))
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

# The computer's own "choose a file" window, run as a small script.
# Mac: AppleScript's "choose file", limited to images.
MAC_PICKER = 'POSIX path of (choose file of type {"public.image"} with prompt "Choose a picture of this clothing item")'
# Windows: the standard Open dialog from PowerShell, limited to image types, shown on top.
WINDOWS_PICKER = (
    "Add-Type -AssemblyName System.Windows.Forms; "
    "$top = New-Object System.Windows.Forms.Form; $top.TopMost = $true; "
    "$d = New-Object System.Windows.Forms.OpenFileDialog; "
    "$d.Title = 'Choose a picture of this clothing item'; "
    "$d.Filter = 'Images|*.jpg;*.jpeg;*.png;*.gif;*.webp'; "
    "if ($d.ShowDialog($top) -eq 'OK') { $d.FileName }"
)


def choose_picture_file():
    """Open the computer's own "choose a file" window (Finder on a Mac, File Explorer on Windows).

    Returns the chosen file's path, or None if the user cancels or the window can't open.
    """
    if sys.platform == "darwin":
        command = ["osascript", "-e", MAC_PICKER]
    elif sys.platform == "win32":
        command = ["powershell", "-NoProfile", "-STA", "-Command", WINDOWS_PICKER]
    else:
        return None  # other systems: the user types or drags the path instead
    try:
        result = subprocess.run(command, capture_output=True, text=True)
    except OSError:
        return None
    path = result.stdout.strip()  # empty if the user pressed Cancel
    if path == "":
        return None
    return path


def add_picture(user_id, clothing_id):
    print("Choose the picture in the window that opens (it may open behind this one).")
    path = choose_picture_file()
    if path is None:
        print("No file chosen. You can also drag the picture into this window, or paste its path.")
    while True:  # keep going until the picture is saved, or the user cancels
        if path is None:
            path = input("Picture file (blank to cancel): ").strip()
            if path == "":
                print("No picture added.")
                return
        try:
            print(images.add_image(user_id, clothing_id, path))
            return
        except ValueError as e:
            # Wrong file, wrong type or too big: let them pick another one
            print("Error:", e)
            print("Please try again: drag the picture into this window, or paste its path.")
            path = None
        except ERRORS as e:
            # The database or picture storage can't be reached: trying again won't help
            print("Error:", e)
            return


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
    row = pick_any_clothing(user_id, "Pictures for which item?")
    if row is None:
        return
    clothing_id = row[0]
    while True:
        print(f"\n--- Pictures for {clothing_label(row)} ---")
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
        names = closet_names(user_id)
    except ERRORS as e:
        print("Error:", e)
        return
    if not found:
        print("You have no outfits yet.")
    for outfit in found:
        print("  - " + outfit_label(outfit, names))


def show_one_outfit(user_id):
    outfit = pick_outfit(user_id, "Which outfit?")
    if outfit is None:
        return
    print(f"{outfit.name}:")
    if outfit.is_empty():
        print("  No items in this outfit yet.")
    for item in outfit.items:
        print(f"  - {item}")


def create_outfit(user_id):
    closet_id = pick_closet(user_id, "Which closet is the outfit for?")
    if closet_id is None:
        return
    name = input("Outfit name: ")
    try:
        outfit = outfits.create_outfit(user_id, closet_id, name)
        print(f"Created outfit {outfit.name}")
    except ERRORS as e:
        print("Error:", e)


def rename_outfit(user_id):
    outfit = pick_outfit(user_id, "Which outfit do you want to rename?")
    if outfit is None:
        return
    name = input("New name: ")
    try:
        print(outfits.rename_outfit(user_id, outfit.outfit_id, name))
    except ERRORS as e:
        print("Error:", e)


def delete_outfit(user_id):
    outfit = pick_outfit(user_id, "Which outfit do you want to delete?")
    if outfit is None:
        return
    if not ask_yes("This also deletes its wear history. Are you sure?"):
        return
    try:
        print(outfits.delete_outfit(user_id, outfit.outfit_id))
    except ERRORS as e:
        print("Error:", e)


def add_to_outfit(user_id):
    outfit = pick_outfit(user_id, "Add an item to which outfit?")
    if outfit is None:
        return
    try:
        rows = get_closet_clothing(user_id, outfit.closet_id)
    except ERRORS as e:
        print("Error:", e)
        return
    # Only offer items that aren't in the outfit yet
    not_in_outfit = []
    for row in rows:
        if not outfit.has_item(row[0]):
            not_in_outfit.append(row)
    print("The item must be in the same closet as the outfit.")
    row = pick_clothing(not_in_outfit, "Which item?")
    if row is None:
        return
    try:
        print(outfits.add_item(user_id, outfit.outfit_id, row[0]))
    except ERRORS as e:
        print("Error:", e)


def remove_from_outfit(user_id):
    outfit = pick_outfit(user_id, "Remove an item from which outfit?")
    if outfit is None:
        return
    labels = []
    for item in outfit.items:
        labels.append(str(item))
    picked = choose(labels, "Which item?")
    if picked is None:
        return
    try:
        print(outfits.remove_item(user_id, outfit.outfit_id, outfit.items[picked].clothing_id))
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
    outfit = pick_outfit(user_id, "Which outfit did you wear?")
    if outfit is None:
        return
    worn = ask_date("Date worn")
    if worn is None:
        return
    try:
        outfits.log_wear(user_id, outfit.outfit_id, worn)
        print(f"Logged {outfit.name} on {worn}")
    except ERRORS as e:
        print("Error:", e)


def show_wear_history(user_id):
    outfit = pick_outfit(user_id, "Which outfit?")
    if outfit is None:
        return
    try:
        dates = outfits.get_wear_history(user_id, outfit.outfit_id)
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
    outfit = pick_outfit(user_id, "Which outfit?")
    if outfit is None:
        return
    old = pick_wear_date(user_id, outfit.outfit_id, "Which date do you want to change?")
    if old is None:
        return
    new = ask_date("New date")
    if new is None:
        return
    try:
        print(usage.update_wear(user_id, outfit.outfit_id, old, new))
    except ERRORS as e:
        print("Error:", e)


def delete_wear_date(user_id):
    # delete_wear is being written by Dean. This works as soon as it exists.
    if not hasattr(usage, "delete_wear"):
        print("Coming soon: deleting a logged date.")
        return
    outfit = pick_outfit(user_id, "Which outfit?")
    if outfit is None:
        return
    worn = pick_wear_date(user_id, outfit.outfit_id, "Which date do you want to delete?")
    if worn is None:
        return
    try:
        print(usage.delete_wear(user_id, outfit.outfit_id, worn))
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
    old = ask_current_password("Current password")
    if old is None:
        return
    new = ask_new_password("New password")
    if new is None:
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
    pw = ask_current_password("Type your password to confirm")
    if pw is None:
        return False
    try:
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
