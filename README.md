# Digi Closet

Digital closet project for CISC 450 Database Design.

Digi Closet keeps track of your clothes. You can sort clothing into closets, attach a
picture to each item, put items together into outfits, and log the days you wore each outfit.
There are two ways to use it, and both share the same backend and data:

- a **command-line app** (`main.py`), and
- a **website** (`app.py`), which you open in a browser.

Data is stored in a PostgreSQL database on Neon, and pictures in Neon Object Storage.

## Everything you need to download

| What | Windows | Mac | Why |
|---|---|---|---|
| **Python 3.10 or newer** | [python.org/downloads](https://www.python.org/downloads/). In the installer, tick **"Add python.exe to PATH"**. | [python.org/downloads](https://www.python.org/downloads/) (or `brew install python`) | Runs the app |
| **Git** (to clone the repo) | [git-scm.com](https://git-scm.com/download/win) | Run `xcode-select --install` in Terminal (or `brew install git`) | Gets the code from GitHub. Not needed if you download the ZIP from GitHub instead. |
| **The Python packages** in `requirements.txt` | installed in step 3 below | installed in step 3 below | Database, passwords, pictures, website |
| **The `.env` file** | from the group | from the group | The database and picture-storage passwords. It's secret, so it's not in GitHub. |
| A web browser | any | any | Only for the website |

Nothing else is needed. The file-choosing window for pictures uses PowerShell on Windows and
`osascript` on a Mac, which both come with the computer. You also need internet access,
because the database and pictures are online.

The packages `requirements.txt` installs:

| Package | What it's for |
|---|---|
| `psycopg[binary]` | Connects to the PostgreSQL database |
| `python-dotenv` | Reads the `.env` file |
| `argon2-cffi` | Hashes and checks passwords |
| `boto3` | Uploads and downloads clothing pictures |
| `Flask` | The website's web server |
| `gunicorn` | The web server Render uses online (skipped on Windows, where it doesn't run) |

## Setup

1. **Get the code.** Clone this repository (or download the ZIP from GitHub and unzip it), then
   open a terminal in the `CISC450-DigiCloset` folder:
   ```
   git clone https://github.com/calvin-white1/CISC450-DigiCloset.git
   cd CISC450-DigiCloset
   ```
2. **Add the `.env` file** to that folder (next to `main.py`). It contains these 5 lines:
   ```
   DATABASE_URL=...
   AWS_ACCESS_KEY_ID=...
   AWS_SECRET_ACCESS_KEY=...
   AWS_ENDPOINT_URL_S3=...
   AWS_REGION=...
   ```
   The values in `.env` are always used, even if your computer already has other AWS settings.
3. **Make a virtual environment and install the packages.** A virtual environment (`.venv`)
   keeps this project's packages separate from the rest of your computer.

   **Windows (PowerShell):**
   ```
   py -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
   **Mac (Terminal):**
   ```
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   ```

## Run the command-line app

**Windows:** `.venv\Scripts\python.exe main.py`
**Mac:** `.venv/bin/python main.py`

The app first checks that it can reach the database. If it can't, it says why (for example,
a missing `.env` file or a wrong password) and stops.

## Run the website

**Windows:** `.venv\Scripts\python.exe app.py`
**Mac:** `.venv/bin/python app.py`

Then open http://localhost:5000 in a browser. Log in or sign up, and you get the same
features as the command-line app (closets, clothing, pictures, outfits, wear history, account).
Logging in sets a session cookie; logging out clears it. Press Ctrl+C in the terminal to stop it.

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

```
CISC450-DigiCloset/
  main.py              start the command-line app here
  app.py               start the website here
  digicloset/          the backend: both main.py and app.py use these
    db.py                connects to the database, loads .env, startup check
    users.py             sign up, log in, change password or email, delete account
    closets.py           closets
    clothing.py          clothing items and which closets they are in
    outfits.py           outfits, their items, and logging wears
    usage.py             changing or deleting logged wears, most worn outfits
    images.py            clothing pictures (upload, view, delete)
  static/              the website's page: index.html, style.css, app.js
  database/
    schema.sql           the database tables (matches the live database)
    migrations/          SQL changes that were applied to the database
  requirements.txt     Python packages to install
  render.yaml, Procfile  how Render runs the website online
  .env                 the secret passwords (you add this; it's not in git)
```

To use a backend module in new code, import it from the package, for example
`from digicloset import clothing`.

## Database tables

`Users`, `Closet`, `Clothing`, `Storage` (which closets each item is in), `Outfits`,
`Wearing` (which items are in each outfit) and `Usage` (the days each outfit was worn).
See `database/schema.sql` for the full definitions.
