"""app.py: the Digi Closet website.

A small Flask web server that puts the existing backend modules (users, closets,
clothing, outfits, usage, images) behind a JSON API and serves a single-page
frontend from the static/ folder. Run locally with:

    py app.py

On Render it is started by gunicorn (see render.yaml / Procfile).

Auth is a signed server-side session cookie: logging in stores the user_id in the
session, and every data endpoint reads it with current_user_id(). The CLI has no
sessions; this is the web layer's own addition and does not change the CLI.
"""
import os
from datetime import date
from functools import wraps

from flask import (Flask, Response, jsonify, request, session,
                   send_from_directory)

from digicloset import closets
from digicloset import clothing
from digicloset import db
from digicloset import images
from digicloset import outfits
from digicloset import usage
from digicloset import users

app = Flask(__name__, static_folder="static", static_url_path="")

# The session cookie is signed with this secret. It MUST be the same value across
# every worker process and every restart, otherwise a cookie signed by one worker
# is rejected by another and the user is bounced back to the login page right after
# logging in. On Render, SECRET_KEY is set in the environment (see render.yaml).
# Locally, we persist a random key to a file so page reloads and multiple workers
# all share it (the file is gitignored).
def _load_secret_key():
    env_key = os.getenv("SECRET_KEY")
    if env_key:
        return env_key
    key_file = os.path.join(os.path.dirname(__file__), ".flask_secret")
    try:
        with open(key_file, "r", encoding="utf-8") as f:
            saved = f.read().strip()
        if saved:
            return saved
    except FileNotFoundError:
        pass
    new_key = os.urandom(32).hex()
    try:
        with open(key_file, "w", encoding="utf-8") as f:
            f.write(new_key)
    except OSError:
        pass  # read-only filesystem: fall back to an in-memory key for this process
    return new_key


app.secret_key = _load_secret_key()
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    # Render serves the site over HTTPS and sets RENDER=true, so there the login cookie is
    # only ever sent over HTTPS. Locally (plain http://localhost) it can't be.
    SESSION_COOKIE_SECURE=os.getenv("RENDER") == "true",
    MAX_CONTENT_LENGTH=11 * 1024 * 1024,  # 11 MB: a little over the 10 MB image limit
)

# Errors the backend raises with a friendly message, same set the CLI catches.
BACKEND_ERRORS = (ValueError, db.DatabaseError, images.StorageError)


# ---------- Helpers ----------

def current_user_id():
    """The logged-in user's ID from the session, or None."""
    return session.get("user_id")


def login_required(view):
    """Wrap an endpoint so it returns 401 unless someone is logged in."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user_id() is None:
            return jsonify(error="Please log in."), 401
        return view(*args, **kwargs)
    return wrapper


def body():
    """The request's JSON body as a dict (empty dict if there is none or it isn't an object)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {}
    return data


def text(data, key):
    """A text value from the JSON body. Missing or null counts as "" (the backend then says
    it can't be empty). Anything that isn't text, like a number, is refused with a message."""
    value = data.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{key.replace('_', ' ').capitalize()} must be text")
    return value


def number(data, key):
    """An ID from the JSON body (a whole number). Anything else is refused with a message."""
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{key.replace('_', ' ').capitalize()} must be a number")
    return value


def error_status(exc):
    """Pick an HTTP status for a backend error.

    ValueError is the user's fault (bad input, not found, duplicate) -> 400.
    Database/storage being unreachable is the server's problem -> 503.
    """
    if isinstance(exc, ValueError):
        return 400
    return 503


def clothing_dict(row):
    """Turn a clothing row (clothing_id, type, color, material, user_id) into JSON."""
    return {"clothing_id": row[0], "type": row[1], "color": row[2], "material": row[3]}


def closet_dict(closet):
    return {
        "closet_id": closet.closet_id,
        "name": closet.closetName,
        "is_default": closet.is_default,
        "item_count": closet.item_count,
    }


def outfit_dict(outfit):
    return {
        "outfit_id": outfit.outfit_id,
        "closet_id": outfit.closet_id,
        "name": outfit.name,
        "items": [
            {"clothing_id": it.clothing_id, "type": it.type,
             "color": it.color, "material": it.material}
            for it in outfit.items
        ],
    }


def parse_date(value):
    """Parse YYYY-MM-DD, or today's date if blank. Raises ValueError if invalid."""
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError("Date must be YYYY-MM-DD, for example 2026-12-14.")
    value = value.strip()
    if value == "":
        return date.today()
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("Date must be YYYY-MM-DD, for example 2026-12-14.") from None


# Any uncaught backend error becomes a clean JSON response instead of an HTML 500 page.
# errorhandler takes one exception class at a time, so register each of them.
def handle_backend_error(exc):
    return jsonify(error=str(exc)), error_status(exc)


for _exc in BACKEND_ERRORS:
    app.register_error_handler(_exc, handle_backend_error)


# ---------- Frontend ----------

def _asset_version():
    """A token that changes whenever app.js or style.css changes, so browsers fetch
    the new files after a deploy instead of serving a stale cached copy."""
    newest = 0.0
    for name in ("app.js", "style.css", "index.html"):
        try:
            newest = max(newest, os.path.getmtime(os.path.join(app.static_folder, name)))
        except OSError:
            pass
    return str(int(newest))


@app.get("/")
def index():
    """Serve index.html with a ?v=<version> added to the style and script links so a
    new deploy busts the browser cache."""
    with open(os.path.join(app.static_folder, "index.html"), "r", encoding="utf-8") as f:
        html = f.read()
    v = _asset_version()
    html = html.replace('href="style.css"', f'href="style.css?v={v}"')
    html = html.replace('src="app.js"', f'src="app.js?v={v}"')
    resp = Response(html, mimetype="text/html")
    # Never cache the HTML shell, so the versioned asset links are always current.
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp


@app.after_request
def _no_cache_js_css(resp):
    """Tell the browser to revalidate app.js and style.css every time, so a stale
    cached copy can't linger after the files change."""
    if request.path.endswith((".js", ".css")):
        resp.headers["Cache-Control"] = "no-cache, must-revalidate"
    return resp


# ---------- Auth ----------

@app.post("/api/signup")
def signup():
    data = body()
    user = users.create_user(
        text(data, "username"), text(data, "password"), text(data, "email"))
    session["user_id"] = user.user_id
    return jsonify(user_id=user.user_id, username=user.username, email=user.email), 201


@app.post("/api/login")
def login():
    data = body()
    user = users.verify_login(text(data, "username"), text(data, "password"))
    if user is None:
        return jsonify(error="Invalid username or password."), 401
    session["user_id"] = user.user_id
    return jsonify(user_id=user.user_id, username=user.username, email=user.email)


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/me")
def me():
    uid = current_user_id()
    if uid is None:
        return jsonify(user=None)
    user = users.get_user(uid)
    if user is None:          # the account was deleted in another session
        session.clear()
        return jsonify(user=None)
    return jsonify(user={"user_id": user.user_id, "username": user.username,
                         "email": user.email})


# ---------- Account ----------

@app.post("/api/account/password")
@login_required
def change_password():
    data = body()
    msg = users.update_password(
        current_user_id(), text(data, "old_password"), text(data, "new_password"))
    return jsonify(message=msg)


@app.post("/api/account/email")
@login_required
def change_email():
    msg = users.update_email(current_user_id(), text(body(), "email"))
    return jsonify(message=msg)


@app.post("/api/account/delete")
@login_required
def delete_account():
    uid = current_user_id()
    password = text(body(), "password")
    user = users.get_user(uid)
    # Verify the password ourselves so a wrong one is a clean 400, then delete the
    # pictures before the account's clothing rows disappear (same order as the CLI).
    if user is None or users.verify_login(user.username, password) is None:
        return jsonify(error="Incorrect password"), 400
    for row in clothing.getAllClothing(uid):
        _delete_picture_if_any(uid, row[0])
    msg = users.delete_user(uid, password)
    session.clear()
    return jsonify(message=msg)


# ---------- Closets ----------

@app.get("/api/closets")
@login_required
def list_closets():
    return jsonify(closets=[closet_dict(c) for c in closets.getClosets(current_user_id())])


@app.post("/api/closets")
@login_required
def add_closet():
    closet = closets.addCloset(text(body(), "name"), current_user_id())
    return jsonify(closet=closet_dict(closet)), 201


@app.put("/api/closets/<int:closet_id>")
@login_required
def rename_closet(closet_id):
    msg = closets.updateCloset(text(body(), "name"), closet_id, current_user_id())
    return jsonify(message=msg)


@app.delete("/api/closets/<int:closet_id>")
@login_required
def delete_closet(closet_id):
    msg = closets.removeCloset(closet_id, current_user_id())
    return jsonify(message=msg)


@app.get("/api/closets/<int:closet_id>/clothing")
@login_required
def closet_clothing(closet_id):
    uid = current_user_id()
    if not closets.validateCloset(closet_id, uid):
        return jsonify(error="Closet does not exist"), 400
    rows = clothing.getClothingInCloset(uid, closet_id)
    result = []
    for row in rows:
        item = clothing_dict(row)
        item["has_image"] = _safe_has_image(uid, row[0])
        result.append(item)
    return jsonify(clothing=result)


# ---------- Clothing ----------

@app.get("/api/clothing")
@login_required
def list_clothing():
    rows = clothing.getAllClothing(current_user_id())
    uid = current_user_id()
    result = []
    for row in rows:
        item = clothing_dict(row)
        item["has_image"] = _safe_has_image(uid, row[0])
        result.append(item)
    return jsonify(clothing=result)


@app.post("/api/clothing")
@login_required
def add_clothing():
    data = body()
    new_id = clothing.addClothing(
        current_user_id(), text(data, "type"), text(data, "color"),
        text(data, "material"), number(data, "closet_id"))
    return jsonify(clothing_id=new_id), 201


@app.put("/api/clothing/<int:clothing_id>")
@login_required
def edit_clothing(clothing_id):
    data = body()
    msg = clothing.updateClothing(
        current_user_id(), clothing_id, text(data, "type"),
        text(data, "color"), text(data, "material"))
    return jsonify(message=msg)


@app.post("/api/clothing/<int:clothing_id>/closets")
@login_required
def put_in_closet(clothing_id):
    """Also put an existing item into another closet."""
    msg = clothing.addToCloset(current_user_id(), clothing_id, number(body(), "closet_id"))
    return jsonify(message=msg)


@app.delete("/api/clothing/<int:clothing_id>/closets/<int:closet_id>")
@login_required
def remove_from_closet(clothing_id, closet_id):
    """Remove an item from one closet. If it's the default closet, the item (and its
    picture) is deleted everywhere, matching the CLI's rule."""
    uid = current_user_id()
    if closet_id == closets.getClosetID(uid):
        _delete_picture_if_any(uid, clothing_id)  # must happen while the item still exists
    msg = clothing.deleteClothing(uid, clothing_id, closet_id)
    return jsonify(message=msg)


# ---------- Pictures ----------

@app.get("/api/clothing/<int:clothing_id>/image")
@login_required
def get_image(clothing_id):
    data, content_type = images.get_image_bytes(current_user_id(), clothing_id)
    return Response(data, mimetype=content_type)


@app.post("/api/clothing/<int:clothing_id>/image")
@login_required
def upload_image(clothing_id):
    file = request.files.get("image")
    if file is None or file.filename == "":
        return jsonify(error="No image file was sent."), 400
    msg = images.add_image_bytes(
        current_user_id(), clothing_id, file.read(), file.filename)
    return jsonify(message=msg)


@app.delete("/api/clothing/<int:clothing_id>/image")
@login_required
def delete_image(clothing_id):
    msg = images.delete_image(current_user_id(), clothing_id)
    return jsonify(message=msg)


# ---------- Outfits ----------

@app.get("/api/outfits")
@login_required
def list_outfits():
    uid = current_user_id()
    closet_id = request.args.get("closet_id", type=int)
    found = outfits.get_outfits(uid, closet_id)
    return jsonify(outfits=[outfit_dict(o) for o in found])


@app.get("/api/outfits/stats")
@login_required
def outfit_stats():
    """Every outfit with how many times it was worn and the last date, most worn first."""
    rows = usage.get_usage_stats(current_user_id())
    return jsonify(stats=[
        {"name": name, "times_worn": times,
         "last_worn": last.isoformat() if last else None}
        for name, times, last in rows
    ])


@app.post("/api/outfits")
@login_required
def create_outfit():
    data = body()
    outfit = outfits.create_outfit(
        current_user_id(), number(data, "closet_id"), text(data, "name"))
    return jsonify(outfit=outfit_dict(outfit)), 201


@app.put("/api/outfits/<int:outfit_id>")
@login_required
def update_outfit(outfit_id):
    """Rename an outfit (body has "name") and/or move it to another closet
    (body has "closet_id"). Either or both may be given."""
    data = body()
    messages = []
    if data.get("closet_id") is not None:
        messages.append(outfits.move_outfit(current_user_id(), outfit_id, number(data, "closet_id")))
    if "name" in data:
        messages.append(outfits.rename_outfit(current_user_id(), outfit_id, text(data, "name")))
    if not messages:
        return jsonify(error="Nothing to update."), 400
    return jsonify(message=" ".join(messages))


@app.delete("/api/outfits/<int:outfit_id>")
@login_required
def delete_outfit(outfit_id):
    msg = outfits.delete_outfit(current_user_id(), outfit_id)
    return jsonify(message=msg)


@app.post("/api/outfits/<int:outfit_id>/items")
@login_required
def add_outfit_item(outfit_id):
    msg = outfits.add_item(current_user_id(), outfit_id, number(body(), "clothing_id"))
    return jsonify(message=msg)


@app.delete("/api/outfits/<int:outfit_id>/items/<int:clothing_id>")
@login_required
def remove_outfit_item(outfit_id, clothing_id):
    msg = outfits.remove_item(current_user_id(), outfit_id, clothing_id)
    return jsonify(message=msg)


# ---------- Wear history ----------

@app.get("/api/outfits/<int:outfit_id>/wears")
@login_required
def wear_history(outfit_id):
    dates = outfits.get_wear_history(current_user_id(), outfit_id)
    return jsonify(dates=[str(d) for d in dates])


@app.post("/api/outfits/<int:outfit_id>/wears")
@login_required
def log_wear(outfit_id):
    worn = parse_date(body().get("date"))
    outfits.log_wear(current_user_id(), outfit_id, worn)
    return jsonify(message=f"Logged on {worn}"), 201


@app.put("/api/outfits/<int:outfit_id>/wears")
@login_required
def change_wear(outfit_id):
    data = body()
    old = parse_date(data.get("old_date"))
    new = parse_date(data.get("new_date"))
    msg = usage.update_wear(current_user_id(), outfit_id, old, new)
    return jsonify(message=msg)


@app.delete("/api/outfits/<int:outfit_id>/wears/<worn>")
@login_required
def delete_wear(outfit_id, worn):
    msg = usage.delete_wear(current_user_id(), outfit_id, parse_date(worn))
    return jsonify(message=msg)


# ---------- Internal helpers ----------

def _safe_has_image(user_id, clothing_id):
    """True if the item has a picture; False if storage isn't set up or is unreachable,
    so the clothing list still loads when image storage is down."""
    try:
        return images.has_image(user_id, clothing_id)
    except (images.StorageError, ValueError):
        return False


def _delete_picture_if_any(user_id, clothing_id):
    """Delete an item's picture if it has one, ignoring storage problems."""
    try:
        if images.has_image(user_id, clothing_id):
            images.delete_image(user_id, clothing_id)
    except BACKEND_ERRORS:
        pass


if __name__ == "__main__":
    # Local testing only: python app.py, then open http://localhost:5000.
    # host 127.0.0.1 = only this computer can open it; debug=False = no debug page that
    # would let someone run code. On Render, gunicorn starts the app instead (render.yaml).
    port = int(os.getenv("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)
