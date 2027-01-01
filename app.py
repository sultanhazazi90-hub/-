import csv
import io
import os
import secrets
import sqlite3
import string
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", secrets.token_hex(32))

DB_PATH = os.environ.get("DATABASE_PATH", str(Path(__file__).with_name("usernames.db")))
ALLOWED = string.ascii_lowercase + string.digits + "._"
LAST_CHAR = string.ascii_lowercase + string.digits + "_"

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

def valid_username(name):
    return (
        isinstance(name, str)
        and len(name) == 4
        and all(ch in ALLOWED for ch in name)
        and name[-1] in LAST_CHAR
    )

@app.get("/")
def index():
    with db() as con:
        favorites = [row["username"] for row in con.execute(
            "SELECT username FROM favorites ORDER BY created_at DESC, id DESC"
        )]
    return render_template("index.html", favorites=favorites)

@app.post("/api/generate")
def generate():
    data = request.get_json(silent=True) or {}
    try:
        count = int(data.get("count", 50))
    except (TypeError, ValueError):
        count = 50
    count = max(1, min(count, 500))

    # Optional character filter: lowercase letters/digits/underscore/dot only.
    allowed = data.get("characters", "")
    if allowed:
        chars = "".join(ch for ch in str(allowed).lower() if ch in ALLOWED)
        if not chars:
            return jsonify(error="أدخل حروفاً أو أرقاماً صالحة."), 400
    else:
        chars = string.ascii_lowercase + string.digits + "_"

    last_chars = "".join(ch for ch in chars if ch != ".")
    if not last_chars:
        return jsonify(error="لا يمكن أن ينتهي الاسم بنقطة."), 400

    names = set()
    attempts = 0
    while len(names) < count and attempts < count * 100:
        name = "".join(secrets.choice(chars) for _ in range(3)) + secrets.choice(last_chars)
        if valid_username(name):
            names.add(name)
        attempts += 1

    return jsonify(names=sorted(names), generated=len(names),
                   note="أسماء مولّدة فقط؛ لم يتم التحقق من توفرها لدى TikTok.")

@app.post("/api/favorites")
def add_favorite():
    data = request.get_json(silent=True) or {}
    name = str(data.get("username", "")).strip().lower()
    if not valid_username(name):
        return jsonify(error="اسم المستخدم غير صالح أو ليس رباعياً."), 400
    try:
        with db() as con:
            con.execute("INSERT OR IGNORE INTO favorites(username) VALUES (?)", (name,))
    except sqlite3.Error:
        return jsonify(error="تعذر حفظ الاسم حالياً."), 500
    return jsonify(ok=True, username=name)

@app.delete("/api/favorites/<name>")
def delete_favorite(name):
    name = name.strip().lower()
    with db() as con:
        con.execute("DELETE FROM favorites WHERE username = ?", (name,))
    return jsonify(ok=True)

@app.get("/api/favorites")
def get_favorites():
    with db() as con:
        rows = con.execute(
            "SELECT username FROM favorites ORDER BY created_at DESC, id DESC"
        ).fetchall()
    return jsonify(favorites=[row["username"] for row in rows])

@app.get("/export.csv")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["TikTok username"])
    with db() as con:
        rows = con.execute(
            "SELECT username FROM favorites ORDER BY created_at DESC, id DESC"
        ).fetchall()
    writer.writerows([["@" + row["username"]] for row in rows])
    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=tiktok_favorites.csv"}
    )

@app.get("/health")
def health():
    return jsonify(status="ok")

init_db()

if __name__ == "__main__":
    # Local development only. Production uses Gunicorn.
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
