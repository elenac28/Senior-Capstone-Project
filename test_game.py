import pytest
import json
import tempfile
import os
from app import app

@pytest.fixture
def client():
    """Create test client with temporary database"""
    db_fd, db_path = tempfile.mkstemp()
    app.config['TESTING'] = True
    app.config['DATABASE'] = db_path
    
    with app.test_client() as client:
        with app.app_context():
            from app import init_db
            init_db()
        yield client
    
    os.close(db_fd)
    os.unlink(db_path)

# /////////////////////
#  pytest game tests
# 

def test_1_home_page_loads(client):
    """Test 1: Main game page loads with correct content"""
    response = client.get('/')
    assert response.status_code == 200
    assert b'Project Breakout' in response.data
    assert b'gameCanvas' in response.data
    print(" TEST 1 PASS: Home page loads correctly")

def test_2_leaderboard_page_loads(client):
    """Test 2: Leaderboard page loads"""
    response = client.get('/leaderboard')
    assert response.status_code == 200
    assert b'Leaderboard' in response.data
    print(" TEST 2 PASS: Leaderboard page loads correctly")

def test_3_instructions_page_loads(client):
    """Test 3: Instructions page loads"""
    response = client.get('/instructions')
    assert response.status_code == 200
    assert b'How to Play' in response.data
    print(" TEST 3 PASS: Instructions page loads correctly")

def test_4_api_get_scores_works(client):
    """Test 4: API can retrieve scores ,should be empty at first"""
    response = client.get('/api/scores')
    assert response.status_code == 200
    assert response.content_type == 'application/json'
    data = json.loads(response.data)
    assert data == []  
    print("TEST 4 PASS: API retrieves scores correctly")

def test_5_api_post_valid_score_works(client):
    """Test 5: API can accept valid score submissions"""
    test_data = {"initials": "ABC", "score": 100}
    response = client.post('/api/scores', json=test_data)
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['ok'] == True
    print("TEST 5 PASS: API accepts valid scores")

def test_6_api_rejects_invalid_initials(client):
    """Test 6:API should reject initials that are too long"""
    test_data = {"initials": "ABCD", "score": 100}  
    response = client.post('/api/scores', json=test_data)
    assert response.status_code == 400
    print(" TEST 6 PASS: API rejects over-length initials")

def test_7_api_rejects_missing_score(client):
    """Test 7: API detects missing required fields"""
    test_data = {"initials": "ABC"} 
    response = client.post('/api/scores', json=test_data)
    assert response.status_code == 400
    print(" TEST 7 PASS: API detects missing score field")

# Playwright + live HTTP server
# -----------------------------
import threading
import socket
import time
from werkzeug.serving import make_server

def _free_port():
    with socket.socket() as s:
        s.bind(("", 0))
        return s.getsockname()[1]

@pytest.fixture
def live_server_url():
    """
    Spin up the Flask app on a random localhost port and return its base URL.
    Uses a throwaway DB (separate from the 'client' fixture).
    """
    # fresh temp DB for the browser tests
    db_fd, db_path = tempfile.mkstemp()
    app.config.update(TESTING=True, DATABASE=db_path)

    with app.app_context():
        from app import init_db
        init_db()

    host = "127.0.0.1"
    port = _free_port()
    server = make_server(host, port, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        # (optional) tiny pause to ensure the socket is listening
        time.sleep(0.05)
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)
        os.close(db_fd)
        os.unlink(db_path)

