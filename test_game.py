import json
import os
import sqlite3
import tempfile
from threading import Thread
from textwrap import dedent

import pytest
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright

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

@pytest.fixture(scope="session")
def live_server_url():
    """
    Live Flask server on a random port with a temporary DB (session-scoped)
    for Playwright UI tests (8–12).
    """
    db_fd, db_path = tempfile.mkstemp()
    app.config["TESTING"] = True
    app.config["DATABASE"] = db_path

    # init DB once
    with app.app_context():
        from app import init_db
        init_db()

    server = make_server("127.0.0.1", 0, app)
    port = server.server_port
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join()
        os.close(db_fd)
        os.unlink(db_path)


@pytest.fixture(scope="session")
def browser():
    """Session-scoped Chromium browser for Playwright UI tests."""
    with sync_playwright() as p:
        browser = p.chromium.launch()  # use .launch(headless=False) to watch
        yield browser
        browser.close()


@pytest.fixture
def page(browser):
    """Fresh page per UI test."""
    page = browser.new_page()
    yield page
    page.close()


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

@pytest.fixture(scope="session")
def live_server_url():
    """
    Live Flask server on a random port with a temporary DB (session-scoped)
    for Playwright UI tests (8–12).
    """
    db_fd, db_path = tempfile.mkstemp()
    app.config["TESTING"] = True
    app.config["DATABASE"] = db_path

    # init DB once
    with app.app_context():
        from app import init_db
        init_db()

    server = make_server("127.0.0.1", 0, app)
    port = server.server_port
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join()
        os.close(db_fd)
        os.unlink(db_path)


@pytest.fixture(scope="session")
def browser():
    """Session-scoped Chromium browser for Playwright UI tests."""
    with sync_playwright() as p:
        browser = p.chromium.launch()  # use .launch(headless=False) to watch
        yield browser
        browser.close()


@pytest.fixture
def page(browser):
    """Fresh page per UI test."""
    page = browser.new_page()
    yield page
    page.close()
