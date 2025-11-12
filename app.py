"""
Flask application for Breakout browser-based game.
This application implements gameplay and manages user scores and keeps a leaderboard using SQLite.
"""
from flask import Flask, render_template, jsonify, request, g
import sqlite3, os, datetime, re

app = Flask(__name__)

# Default DB location (can be overridden by app.config['DATABASE'])
os.makedirs(app.instance_path, exist_ok=True)
app.config.setdefault("DATABASE", os.path.join(app.instance_path, "leaderboard.db"))

# ---------------- DB helpers ----------------

def get_db():
    """Get a request-scoped sqlite connection using the configured DB path."""
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()

# replace your current init_db() with this:

def init_db(db_path: str | None = None):
    """
    Initialize the database file (no Flask app context required).
    Creates the scores table if it doesn't exist.
    """
    path = db_path or app.config["DATABASE"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    con = sqlite3.connect(path)
    try:
        con.execute("""
            CREATE TABLE IF NOT EXISTS scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                initials TEXT NOT NULL,
                score REAL NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        con.commit()
    finally:
        con.close()


def top_10():
    """
    Return the top 10 submitted rows overall (not grouped by player),
    ordered by score DESC then id ASC (stable for equal scores).
    """
    db = get_db()
    rows = db.execute(
        "SELECT initials AS player, score FROM scores "
        "ORDER BY score DESC, id ASC LIMIT 10"
    ).fetchall()
    return [dict(r) for r in rows]

def insert_score(initials: str, score):
    """
    Validate and insert a new score row (no upsert). Raise ValueError on bad input.
    """
    if not isinstance(initials, str):
        raise ValueError("initials must be a string")
    initials = initials.strip().upper()

    # 1–3 letters, A–Z only; do NOT truncate
    if not (1 <= len(initials) <= 3) or not re.fullmatch(r"[A-Z]+", initials):
        raise ValueError("initials must be 1–3 letters A–Z")

    # numeric score (int/float)
    if not isinstance(score, (int, float)):
        raise ValueError("score must be numeric")

    db = get_db()
    db.execute(
        "INSERT INTO scores (initials, score, created_at) VALUES (?, ?, ?)",
        (initials.strip().upper(), float(score), datetime.datetime.utcnow().isoformat())
    )
    db.execute("""
        DELETE FROM scores
        WHERE id NOT IN (
            SELECT id FROM scores
            ORDER BY score DESC, id ASC
            LIMIT 10
        )
    """)
    db.commit()

# ---------------- Pages ----------------

@app.route("/")
def home():
    """Render the home page."""
    return render_template("index.html")

@app.route("/leaderboard")
def leaderboard_page():
    """Render the leaderboard page."""
    return render_template("leaderboard.html")

@app.route("/instructions")
def instructions_page():
    """Render the instructions page."""
    return render_template("instructions.html")

# ---------------- APIs ----------------

@app.get("/api/scores")
def get_scores():
    """Get the top 10 scores as JSON."""
    return jsonify(top_10())

@app.post("/api/scores")
def post_score():
    """
    Insert a new score from the request payload; return 400 on invalid input.
    Expected payload: {"initials": "ABC", "score": 123}
    """
    try:
        data = request.get_json(force=True) or {}
        initials = data.get("initials", "")
        score = data.get("score", None)
        insert_score(initials, score)
        return jsonify({"ok": True})
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400

# Initialize schema on import for non-test runs
with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(debug=True, port=5000)
