import os, sys
# Add the project root folder to the import path so we can import app.py
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import app as app_module
from app import app as flask_app


def make_test_client(tmp_path):
    """
    Create a test client that uses a temporary database.
    This ensures each test starts with a clean leaderboard.
    """
    # Create a temporary database file inside pytest's temp directory
    app_module.DB_PATH = str(tmp_path / "leaderboard.db")

    # Make sure the folder exists
    os.makedirs(os.path.dirname(app_module.DB_PATH), exist_ok=True)

    # Reinitialize the database so the scores table exists
    app_module.init_db()

    # Enable testing mode for Flask
    flask_app.config["TESTING"] = True

    # Return a Flask test client (used to send GET/POST requests)
    with flask_app.test_client() as c:
        yield c


def test_get_scores_initially_empty(tmp_path):
    """
    Test that a brand-new leaderboard starts empty.
    """
    for c in make_test_client(tmp_path):
        # Request the current scores from the API
        resp = c.get("/api/scores")

        # Expect success (HTTP 200)
        assert resp.status_code == 200

        # Expect the response to be an empty list since no scores exist yet
        assert resp.get_json() == []


def test_post_score_and_fetch(tmp_path):
    """
    Test that adding a single score works correctly.
    """
    for c in make_test_client(tmp_path):
        # Create fake score data
        payload = {"initials": "abc", "score": 12}

        # Send it to the /api/scores route
        r = c.post("/api/scores", json=payload)

        # Expect success 
        assert r.status_code == 200

        # Get the leaderboard again
        r2 = c.get("/api/scores")
        data = r2.get_json()

        # Check that the new score appears and initials are uppercased
        assert any(row["player"] == "ABC" and row["score"] == 12 for row in data)


def test_reject_bad_payloads(tmp_path):
    """
    Test that invalid or incomplete score submissions are rejected.
    """
    # Invalid examples: empty initials, too long, numbers, symbols, non-numeric score
    bad = [
        {}, {"initials": ""}, {"initials": "ABCD", "score": 10},
        {"initials": "A1", "score": 10}, {"initials": "AB", "score": "ten"}
    ]

    for c in make_test_client(tmp_path):
        for payload in bad:
            r = c.post("/api/scores", json=payload)

            # Expect a 400 status for bad input
            assert r.status_code == 400


def test_top10_cap_and_sort(tmp_path):
    """
    Test that the leaderboard keeps only the top 10 scores
    and that they are sorted from highest to lowest.
    """
    for c in make_test_client(tmp_path):

        # Use only valid letter-only initials for the test players
        initials_cycle = ["AAA", "BBB", "CCC"]

        # Insert 12 scores (from 1 to 12)
        # Since only the top 10 should stay, the two lowest (1 and 2) will be removed
        for s in range(1, 13):
            r = c.post("/api/scores", json={"initials": initials_cycle[s % 3], "score": s})

            # Make sure each POST request succeeded
            assert r.status_code == 200

        # Now request the leaderboard
        r = c.get("/api/scores")

        # Extract just the score values from the JSON response
        scores = [row["score"] for row in r.get_json()]

        # Check that there are exactly 10 scores (not all 12)
        assert len(scores) == 10

        # Check that the scores are in descending order
        assert scores == sorted(scores, reverse=True)

        # Confirm that the highest score is 12 and the lowest remaining is 3
        assert scores[0] == 12 and scores[-1] == 3
