from flask import Flask, render_template, jsonify, request
import sqlite3, os, datetime

app = Flask(__name__)

# --- DB helpers ---
DB_PATH = os.path.join(app.instance_path, "leaderboard.db")
os.makedirs(app.instance_path, exist_ok=True)

def init_db():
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
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            "SELECT initials, score FROM scores ORDER BY score DESC, id ASC LIMIT 10"
        )
        return [{"player": r[0], "score": r[1]} for r in cur.fetchall()]

def insert_score(initials, score):
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO scores (initials, score, created_at) VALUES (?, ?, ?)",
            (initials, int(score), datetime.datetime.utcnow().isoformat())
        )

# --- Pages ---
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/leaderboard")
def leaderboard_page():
    return render_template("leaderboard.html")

@app.route("/instructions")
def instructions_page():
    return render_template("instructions.html")

# --- APIs ---
@app.get("/api/scores")
def get_scores():
    return jsonify(top_10())

@app.post("/api/scores")
def post_score():
    data = request.get_json(force=True) or {}
    initials = (data.get("initials") or "").strip().upper()[:3]
    score = data.get("score")
    if not initials or not isinstance(score, (int, float)):
        return jsonify({"ok": False, "error": "Bad payload"}), 400
    insert_score(initials, int(score))
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
