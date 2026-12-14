"""digicloset: the Digi Closet backend.

Both front ends use these modules:
  main.py (the command-line menus) and app.py (the website).

  db.py        connects to the Neon database and loads the .env file
  users.py     sign up, log in, change password or email, delete account
  closets.py   closets (every user has a Default closet that holds all their clothing)
  clothing.py  clothing items, and putting them in or taking them out of closets
  outfits.py   outfits, the items in them, and logging when they were worn
  usage.py     changing or deleting a logged wear date, most-worn stats
  images.py    clothing pictures in Neon Object Storage
"""
