"""images.py: pictures of clothing items, stored in the Neon Object Storage bucket.

Each item has at most one picture, saved under the key "clothing/<clothing_id>",
so no database column is needed: the clothing ID is enough to find it.
The bucket's credentials come from .env (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY,
AWS_ENDPOINT_URL_S3, AWS_REGION), which `neon deploy` / `neon env pull` writes.
Every function takes user_id first and checks the user owns the item.
"""
import mimetypes
import os
import subprocess
import sys
import tempfile

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from digicloset import db  # importing db loads .env, which holds the bucket credentials
from digicloset.db import get_connection

BUCKET = "uploads"
ALLOWED_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                 ".gif": "image/gif", ".webp": "image/webp"}
MAX_BYTES = 10 * 1024 * 1024  # 10 MB


class StorageError(Exception):
    """The image storage can't be reached. The message says why, in plain English."""


def _client():
    """Return an S3 client for the Neon bucket (Neon requires path-style addressing)."""
    if not os.getenv("AWS_ACCESS_KEY_ID") or not os.getenv("AWS_ENDPOINT_URL_S3"):
        raise StorageError("Image storage isn't set up. Run `neon env pull` to add the "
                           "bucket credentials to your .env file.")
    return boto3.client("s3", config=Config(s3={"addressing_style": "path"}))


def _key(clothing_id):
    return f"clothing/{clothing_id}"


def _check_owner(user_id, clothing_id):
    """Raise ValueError unless the item is in the user's default closet (which holds all their clothing)."""
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            'SELECT 1 FROM "Storage" s JOIN "Closet" c ON c.closet_id = s.closet_id '
            'WHERE s.clothing_id = %s AND c.user_id = %s AND c.is_default',
            (clothing_id, user_id),
        )
        if cursor.fetchone() is None:
            raise ValueError("Clothing item not found")


# Error codes that mean the bucket keys in .env are wrong, old, or for another branch
BAD_KEY_CODES = ("InvalidAccessKeyId", "SignatureDoesNotMatch", "AccessDenied", "403")


def _storage_call(action):
    """Run a bucket operation, turning connection and key errors into StorageError."""
    try:
        return action()
    except ClientError as e:
        code = e.response.get("Error", {}).get("Code", "")
        if code in BAD_KEY_CODES:
            raise StorageError("The picture storage keys in your .env file are wrong or out of date. "
                               "Get the current .env from your group and try again.") from None
        if code in ("NoSuchKey", "404", "NotFound"):
            raise  # "no picture": handled by the caller
        raise StorageError(f"Image storage error ({code}). Please try again later.") from None
    except BotoCoreError as e:
        raise StorageError(f"Can't reach image storage. Check your internet connection. ({type(e).__name__})") from None


def clean_path(file_path):
    """Tidy up a path that was dragged or pasted into the terminal.

    Dragging a file into PowerShell can add "& " in front and quotes around it,
    "Copy as path" in File Explorer adds double quotes, and dragging into the
    Mac Terminal puts a backslash before each space. This removes them.
    """
    file_path = file_path.strip()
    if file_path.startswith("& "):
        file_path = file_path[2:].strip()
    file_path = file_path.strip('"').strip("'")
    if os.sep == "/":
        # Mac/Linux: dragging a file into Terminal writes spaces as "\ "
        file_path = file_path.replace("\\ ", " ")
    return file_path


def add_image(user_id, clothing_id, file_path):
    """Upload a picture for one of the user's clothing items (replaces any old picture).

    Raises ValueError if the item isn't the user's, the file doesn't exist,
    isn't a supported image type, or is too large.
    """
    _check_owner(user_id, clothing_id)
    file_path = clean_path(file_path)
    if not os.path.isfile(file_path):
        raise ValueError("That file doesn't exist")
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in ALLOWED_TYPES:
        raise ValueError("Image must be a .jpg, .jpeg, .png, .gif or .webp file")
    if os.path.getsize(file_path) > MAX_BYTES:
        raise ValueError("Image must be 10 MB or smaller")

    s3 = _client()
    with open(file_path, "rb") as f:
        _storage_call(lambda: s3.put_object(Bucket=BUCKET, Key=_key(clothing_id),
                                            Body=f, ContentType=ALLOWED_TYPES[ext]))
    return "Image saved"


def add_image_bytes(user_id, clothing_id, data, filename):
    """Upload a picture from in-memory bytes (used by the website's file upload).

    Works like add_image but takes the file's bytes and original name instead of a
    path on disk, so it runs on a server where there is no local file. Raises
    ValueError if the item isn't the user's, the type isn't supported, or it's too big.
    """
    _check_owner(user_id, clothing_id)
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_TYPES:
        raise ValueError("Image must be a .jpg, .jpeg, .png, .gif or .webp file")
    if len(data) == 0:
        raise ValueError("The image file is empty")
    if len(data) > MAX_BYTES:
        raise ValueError("Image must be 10 MB or smaller")

    s3 = _client()
    _storage_call(lambda: s3.put_object(Bucket=BUCKET, Key=_key(clothing_id),
                                        Body=data, ContentType=ALLOWED_TYPES[ext]))
    return "Image saved"


def get_image_bytes(user_id, clothing_id):
    """Return (bytes, content_type) for the item's picture, for serving over HTTP.

    Raises ValueError if the item isn't the user's or has no picture.
    """
    _check_owner(user_id, clothing_id)
    s3 = _client()
    try:
        obj = _storage_call(lambda: s3.get_object(Bucket=BUCKET, Key=_key(clothing_id)))
    except ClientError:
        raise ValueError("This item has no image") from None
    content_type = obj.get("ContentType", "application/octet-stream")
    return obj["Body"].read(), content_type


def has_image(user_id, clothing_id):
    """Return True if the user's clothing item has a picture."""
    _check_owner(user_id, clothing_id)
    s3 = _client()
    try:
        _storage_call(lambda: s3.head_object(Bucket=BUCKET, Key=_key(clothing_id)))
        return True
    except ClientError:
        return False  # 404: no picture for this item


def download_image(user_id, clothing_id, folder=None):
    """Download the item's picture to a local file and return its path.

    Saves to the system temp folder unless another folder is given.
    Raises ValueError if the item isn't the user's or has no picture.
    """
    _check_owner(user_id, clothing_id)
    s3 = _client()
    try:
        obj = _storage_call(lambda: s3.get_object(Bucket=BUCKET, Key=_key(clothing_id)))
    except ClientError:
        raise ValueError("This item has no image") from None
    ext = mimetypes.guess_extension(obj.get("ContentType", "")) or ".img"
    path = os.path.join(folder or tempfile.gettempdir(), f"digicloset_{clothing_id}{ext}")
    with open(path, "wb") as f:
        f.write(obj["Body"].read())
    return path


def open_image(user_id, clothing_id):
    """Download the item's picture and open it in the computer's default image viewer."""
    path = download_image(user_id, clothing_id)
    if sys.platform == "win32":
        os.startfile(path)                     # Windows: opens with the default image app
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])       # Mac: opens in Preview (or the default app)
    else:
        subprocess.Popen(["xdg-open", path])   # Linux
    return path


def delete_image(user_id, clothing_id):
    """Delete the item's picture. Raises ValueError if the item isn't the user's or has no picture."""
    if not has_image(user_id, clothing_id):
        raise ValueError("This item has no image")
    s3 = _client()
    _storage_call(lambda: s3.delete_object(Bucket=BUCKET, Key=_key(clothing_id)))
    return "Image deleted"
