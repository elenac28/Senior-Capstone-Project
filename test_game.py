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

# -----------------------------
# Your Playwright UI tests
# Requires: pytest-playwright (provides the 'page' fixture)
# -----------------------------

def _boot_menu_overlay(page, base_url: str):
    """
    Open home page, make sure menu.js is active, and wait for #start-menu-overlay.
    If the template didn't include menu.js, fall back to injecting it.
    """
    page.goto(base_url + "/")
    # Ensure DOM is ready and trigger listeners menu.js may have registered
    page.wait_for_load_state("domcontentloaded")
    page.evaluate("document.dispatchEvent(new Event('DOMContentLoaded'))")

    # If the page doesn't include menu.js, inject it (keeps test self-contained)
    has_menu_script = page.evaluate("""
        !!document.querySelector('script[src*="menu.js"]')
    """)
    if not has_menu_script:
        # Try to load from /static/menu.js
        page.add_script_tag(url=base_url + "/static/menu.js")
        page.evaluate("document.dispatchEvent(new Event('DOMContentLoaded'))")

    # Wait for overlay (give a little time in CI/slow boots)
    page.wait_for_selector("#start-menu-overlay", timeout=8000)


def test_8_menu_overlay_renders(live_server_url, page):
    """Overlay shows with title and 3 buttons."""
    _boot_menu_overlay(page, live_server_url)
    assert page.is_visible("#start-menu-overlay")
    assert page.get_by_text("Break Out").is_visible()
    assert page.locator("#startBtn").is_visible()
    assert page.locator("#howToBtn").is_visible()
    assert page.locator("#leaderBtn").is_visible()


def test_9_keys_blocked_until_start(live_server_url, page):
    """Arrow keys should be blocked before Start, allowed after."""
    _boot_menu_overlay(page, live_server_url)

    # Count document-level keydowns that reach bubble phase
    page.evaluate("""
        window.__keyHits = 0;
        document.addEventListener('keydown', () => { window.__keyHits++; }, false);
    """)

    # While menu open: blocked
    page.keyboard.press("ArrowLeft")
    assert page.evaluate("window.__keyHits") == 0

    # Click Start -> overlay removed
    page.click("#startBtn")
    page.wait_for_selector("#start-menu-overlay", state="detached", timeout=8000)

    # Now keys should flow
    page.evaluate("window.__keyHits = 0")
    page.keyboard.press("ArrowLeft")
    assert page.evaluate("window.__keyHits") == 1


def test_10_start_dispatches_space(live_server_url, page):
    """Start button should synthesize a Space keydown so the game starts."""
    _boot_menu_overlay(page, live_server_url)
    page.evaluate("""
        window.__spaceHits = 0;
        document.addEventListener('keydown', e => {
            if (e.code === 'Space') window.__spaceHits++;
        }, false);
    """)
    page.click("#startBtn")
    page.wait_for_selector("#start-menu-overlay", state="detached", timeout=8000)
    assert page.evaluate("window.__spaceHits") >= 1


def test_11_how_to_button_navigates(live_server_url, page):
    """How to Play button should navigate to /instructions."""
    _boot_menu_overlay(page, live_server_url)
    page.click("#howToBtn")
    page.wait_for_url("**/instructions", timeout=8000)
    assert page.get_by_text("How to Play").is_visible()


def test_12_leaderboard_button_navigates(live_server_url, page):
    """Leaderboard button should navigate to /leaderboard."""
    _boot_menu_overlay(page, live_server_url)
    page.click("#leaderBtn")
    page.wait_for_url("**/leaderboard", timeout=8000)
    assert page.get_by_text("Leaderboard").is_visible()
