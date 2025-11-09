"""
Flask application for Breakout browser-based game.
This application implements gameplay and manages user scores and keeps a leaderboard using SQLite.
"""
from flask import Flask, render_template, jsonify, request
import sqlite3, os, datetime

app = Flask(__name__)

# --- DB helpers ---
DB_PATH = os.path.join(app.instance_path, "leaderboard.db")
os.makedirs(app.instance_path, exist_ok=True)

def init_db():
    """
    Initialize the database and create the scores table if it does not exist.
    """
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                initials TEXT NOT NULL,
                score INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
init_db()

def top_10():
        """
    this gets the top 10 scores from the database.

    Returns:
        list: A list of dictionaries containing player initials and scores.
    """
        with sqlite3.connect(DB_PATH) as con:
         cur = con.execute(
            "SELECT initials, score FROM scores ORDER BY score DESC, id ASC LIMIT 10"
        )
        return [{"player": r[0], "score": r[1]} for r in cur.fetchall()]

def insert_score(initials, score):
    """
    Insert a new score or update an existing player's highest score.
    Args:
        initials (str): The player's initials.
        score (int): The player's score.
    """
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        cur = con.cursor()

        # Check if player already exists
        cur.execute("SELECT score FROM scores WHERE initials = ?", (initials,))
        row = cur.fetchone()

        if row:
            # Update only if this score is higher
            if score > row["score"]:
                cur.execute(
                    "UPDATE scores SET score = ?, created_at = ? WHERE initials = ?",
                    (score, datetime.datetime.utcnow().isoformat(), initials)
                )
        else:
            # Insert new player
            cur.execute(
                "INSERT INTO scores (initials, score, created_at) VALUES (?, ?, ?)",
                (initials, int(score), datetime.datetime.utcnow().isoformat())
            )

        con.commit()


# --- Pages ---
@app.route("/")
def home():
    """
    route to render the home page.
    """
    return render_template("index.html")

@app.route("/leaderboard")
def leaderboard_page():
    """
    Renders the leaderboard page.
    """
    return render_template("leaderboard.html")

@app.route("/instructions")
def instructions_page():
    """
    Render the instructions page.
    """
    return render_template("instructions.html")

# --- APIs ---
@app.get("/api/scores")
def get_scores():
    """
    Get the top 10 scores as JSON.
    Returns:
        json: A JSON response containing the top 10 scores.
    """
    return jsonify(top_10())

@app.post("/api/scores")
def post_score():
    """
    This route helps to  insert a new score from the request payload.
    Returns:
        json: A JSON response indicating success or failure.
    """
    data = request.get_json(force=True) or {}
    initials = (data.get("initials") or "").strip().upper()[:3]
    score = data.get("score")
    if not initials or not isinstance(score, (int, float)):
        return jsonify({"ok": False, "error": "Bad payload"}), 400
    insert_score(initials, int(score))
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
