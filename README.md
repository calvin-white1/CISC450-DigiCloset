# Digi Closet

Digital closet project for CISC 450 Database Design.

Digi Closet is a command-line app for keeping track of your clothes. You can sort clothing
into closets, attach a picture to each item, put items together into outfits, and log the
days you wore each outfit. Data is stored in a PostgreSQL database on Neon, and pictures are
stored in Neon Object Storage.

## What you need

- **Python 3.10 or newer**. Check with `python --version`.
- **The `.env` file** with the database and image-storage credentials. This file is secret,
  so it is not in GitHub. The instructor receives it from the group directly.
- Internet access (the database and pictures are online).

## Setup

1. Download or clone this repository and open a terminal in the `CISC450-DigiCloset` folder.
2. Put the `.env` file in that same folder (next to `main.py`). It contains these values:
   ```
   DATABASE_URL=...
   AWS_ACCESS_KEY_ID=...
   AWS_SECRET_ACCESS_KEY=...
   AWS_ENDPOINT_URL_S3=...
   AWS_REGION=...
   ```
3. Install the Python packages:
   ```
   pip install -r requirements.txt
   ```
   (If `pip` isn't found, try `python -m pip install -r requirements.txt`.)

## Run (command-line app)

```
python main.py
```

The app first checks that it can reach the database. If it can't, it says why (for example,
a missing `.env` file or a wrong password) and stops.

## Run (website)

The same backend is also available as a website. It uses Flask and talks to the same Neon
database and picture storage, so the `.env` file above is all it needs locally.

```
python app.py
```

Then open http://localhost:5000 in a browser. Log in or sign up, and you get the same
features as the command-line app (closets, clothing, pictures, outfits, wear history, account).
Logging in sets a session cookie; logging out clears it.

### Deploying the website on Render

[Render](https://render.com) runs the website so others can use it over the internet.

1. Push this repository to GitHub.
2. In Render: **New -> Blueprint**, pick this repository. Render reads `render.yaml` and
   creates a web service that installs `requirements.txt` and runs `gunicorn app:app`.
3. In the service's **Environment** settings, fill in the secret values (they are not in git):
   `DATABASE_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ENDPOINT_URL_S3`,
   `AWS_REGION` — the same values as in your `.env`. `SECRET_KEY` is generated for you.
4. Render builds and gives you a public URL.

Locally, `SECRET_KEY` is optional (a random one is used each run, so sessions reset on
restart). On Render, keep the generated `SECRET_KEY` so logins survive restarts.

## Using the app

Every screen is a numbered menu: type the number and press Enter. `0` goes back.

1. **Sign up** with a username, email and password. Rules:
   - Username: 5 to 20 letters and numbers, no spaces
   - Password: 8 to 12 characters with an uppercase letter, a lowercase letter, a number and a
     special character (like `!`)
2. **Log in.** Every new account gets a closet called **Default**.
3. From the main menu:

| Menu | What you can do |
|---|---|
| Closets | View your closets (with item counts), view the clothing in one closet, add, rename, delete |
| Clothing | View all clothing, add, edit, put an item in another closet, remove an item from a closet, pictures |
| Outfits | View outfits, view one outfit's items, create, rename, delete, add or remove items |
| Wear history | Log that you wore an outfit, view its history, change or delete a date, see your most worn outfits |
| Account | View your account, change password, change email, delete your account |

You never type an ID. Whenever you need to pick a closet, clothing item, outfit or wear date,
the app shows a numbered list, and you type the number next to the one you want (`0` cancels).

### How closets work

- The **Default** closet holds **all** of your clothing. When you add an item to any closet,
  it is also put in Default.
- An item can be in several closets at once (for example Default, Winter and Office).
- Removing an item from a regular closet only takes it out of that closet.
  **Removing an item from Default deletes it everywhere**, including from outfits, and deletes
  its picture. The app asks you to confirm first.
- Deleting a closet moves its clothing to Default and deletes the closet's outfits.
  The Default closet can't be deleted.
- An outfit belongs to one closet, and only items in that closet can be added to it.

### Pictures

In **Clothing > Pictures**, pick an item from the list, then:
- **Add or replace picture:** a "choose a file" window opens (Finder on a Mac, File Explorer
  on Windows) showing only images. Pick the picture and click **Open**. If the window doesn't
  open or you cancel, you can drag the file into the terminal window or paste its path instead.
  It must be a .jpg, .jpeg, .png, .gif or .webp file, up to 10 MB. If the file is wrong, the app
  says why and asks again; a blank answer cancels.
- **View picture** downloads it and opens it in your computer's image viewer (Photos on
  Windows, Preview on a Mac).
- **Delete picture** removes it.

### Dates

Dates are typed as `YYYY-MM-DD` (for example `2026-12-14`). Leave it blank to use today.
Dates in the future can't be logged, and an outfit can be logged only once per day.

## Files

| File | What it does |
|---|---|
| `main.py` | The command-line menus (start the CLI here) |
| `app.py` | The website: Flask JSON API over the backend, serves the frontend (start the website here) |
| `static/` | The website frontend (`index.html`, `style.css`, `app.js`) |
| `render.yaml`, `Procfile` | How Render runs the website |
| `db.py` | Connects to the database and shows the startup check |
| `users.py` | Sign up, log in, change password or email, delete account |
| `closets.py` | Closets |
| `clothing.py` | Clothing items and which closets they are in |
| `images.py` | Clothing pictures (upload, view, delete) |
| `outfits.py` | Outfits, their items, and logging wears |
| `usage.py` | Changing or deleting logged wears, most worn outfits |
| `digicloset_schema.sql` | The database tables (matches the live database) |
| `migrations/` | SQL changes that were applied to the database |
| `requirements.txt` | Python packages to install |

## Database tables

`Users`, `Closet`, `Clothing`, `Storage` (which closets each item is in), `Outfits`,
`Wearing` (which items are in each outfit) and `Usage` (the days each outfit was worn).
See `digicloset_schema.sql` for the full definitions.
