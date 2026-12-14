# Digi Closet

CISC 450 Database Design final project. Digi Closet keeps track of your clothes: sort them
into closets, add a picture of each item, build outfits, and log the days you wore them.

**Live website:** https://cisc450-digicloset.onrender.com
(the first load can take about a minute while the free server wakes up)

There is also a command-line app. Both use the same backend and data: a PostgreSQL database
on Neon, with pictures in Neon Object Storage.

## Setup

You need **Python 3.10+**, an internet connection, and the **`.env` file** from the group
(it holds the database and storage passwords, so it is not in GitHub).

1. Clone the repo and open a terminal in it:
   ```
   git clone https://github.com/calvin-white1/CISC450-DigiCloset.git
   cd CISC450-DigiCloset
   ```
2. Put the `.env` file in this folder, next to `main.py`.
3. Install the packages:
   ```
   # Mac
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt

   # Windows (PowerShell)
   py -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

## Run it

| | Mac | Windows |
|---|---|---|
| Command-line app | `.venv/bin/python main.py` | `.venv\Scripts\python.exe main.py` |
| Website | `.venv/bin/python app.py` | `.venv\Scripts\python.exe app.py` |

The website runs at http://localhost:5000. On a Mac, if that port is taken (AirPlay uses it),
run `PORT=8000 .venv/bin/python app.py` and open http://localhost:8000 instead.

## Using the app

Sign up with a username (5–20 letters/numbers) and a password (8–12 characters with an
uppercase letter, a lowercase letter, a number and a special character). In the command-line
app, every screen is a numbered menu and `0` goes back.

| Section | What you can do |
|---|---|
| Closets | View, add, rename and delete closets; view the clothing in one closet |
| Clothing | Add, edit and remove items; put an item in more than one closet; add a picture |
| Outfits | Create, rename and delete outfits; add or remove items |
| Wear history | Log when you wore an outfit; view, change or delete dates; see most worn outfits |
| Account | Change password or email; delete your account |

How closets work:
- Every account gets a **Default** closet that holds all of your clothing.
- An item can be in several closets. Removing it from a regular closet only takes it out of
  that closet; removing it from Default deletes it everywhere.
- Deleting a closet moves its clothing to Default and deletes its outfits.
- An outfit belongs to one closet and can only use items in that closet.

Pictures can be .jpg, .png, .gif or .webp, up to 10 MB. Dates are `YYYY-MM-DD`; a blank date
means today.

## Files

```
main.py           command-line app
app.py            website (Flask); static/ has its HTML, CSS and JavaScript
digicloset/       backend used by both: users, closets, clothing, outfits, usage, images, db
database/         schema.sql (all tables) and migrations/
requirements.txt  Python packages
render.yaml, Procfile   settings for hosting on Render
```

## Database

Seven tables: `Users`, `Closet`, `Clothing`, `Storage` (which closets each item is in),
`Outfits`, `Wearing` (which items are in each outfit) and `Usage` (the days each outfit was
worn). Full definitions are in `database/schema.sql`.
