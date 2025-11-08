import json
import os
import tempfile
from threading import Thread
from contextlib import contextmanager

import pytest
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright

from app import app


# ---------- Infra: live server with a temp DB (matches your client fixture idea) ----------
@pytest.fixture(scope="session")
def live_server_url():
    # Use a temp DB like your existing client() fixture
    db_fd, db_path = tempfile.mkstemp()
    app.config["TESTING"] = True
    app.config["DATABASE"] = db_path

    # Run Flask app on a random free port
    server = make_server("127.0.0.1", 0, app)
    port = server.server_port
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        # Initialize DB once
        with app.app_context():
            from app import init_db
            init_db()
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join()
        os.close(db_fd)
        os.unlink(db_path)


# ---------- Playwright fixtures (no pytest plugins required) ----------
@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch()  # set headless=False to watch it
        yield browser
        browser.close()

@pytest.fixture
def page(browser):
    page = browser.new_page()
    yield page
    page.close()


# =========================
#  UI tests for menu.js
# =========================

def test_8_menu_overlay_renders(live_server_url, page):
    """Overlay shows with title and 3 buttons."""
    page.goto(live_server_url + "/")
    page.wait_for_selector("#start-menu-overlay")
    assert page.is_visible("#start-menu-overlay")
    assert page.get_by_text("Break Out").is_visible()
    assert page.locator("#startBtn").is_visible()
    assert page.locator("#howToBtn").is_visible()
    assert page.locator("#leaderBtn").is_visible()


def test_9_keys_blocked_until_start(live_server_url, page):
    """Arrow keys should be blocked before Start, allowed after."""
    page.goto(live_server_url + "/")
    page.wait_for_selector("#start-menu-overlay")

    # Count document-level keydowns that reach the page (bubble phase)
    page.evaluate("""
        window.__keyHits = 0;
        document.addEventListener('keydown', () => { window.__keyHits++; }, false);
    """)

    # While menu open: blocked
    page.keyboard.press("ArrowLeft")
    assert page.evaluate("window.__keyHits") == 0

    # Click Start -> overlay removed
    page.click("#startBtn")
    page.wait_for_selector("#start-menu-overlay", state="detached")

    # Now keys should flow
    page.evaluate("window.__keyHits = 0")
    page.keyboard.press("ArrowLeft")
    assert page.evaluate("window.__keyHits") == 1


def test_10_start_dispatches_space(live_server_url, page):
    """Start button should synthesize a Space key event (your game listens for this)."""
    page.goto(live_server_url + "/")
    page.wait_for_selector("#start-menu-overlay")
    page.evaluate("""
        window.__spaceHits = 0;
        document.addEventListener('keydown', e => {
            if (e.code === 'Space') window.__spaceHits++;
        }, false);
    """)
    page.click("#startBtn")
    page.wait_for_selector("#start-menu-overlay", state="detached")
    assert page.evaluate("window.__spaceHits") >= 1


def test_11_how_to_button_navigates(live_server_url, page):
    """How to Play button should navigate to /instructions."""
    page.goto(live_server_url + "/")
    page.wait_for_selector("#howToBtn")
    page.click("#howToBtn")
    page.wait_for_url("**/instructions")
    assert page.get_by_text("How to Play").is_visible()


def test_12_leaderboard_button_navigates(live_server_url, page):
    """Leaderboard button should navigate to /leaderboard."""
    page.goto(live_server_url + "/")
    page.wait_for_selector("#leaderBtn")
    page.click("#leaderBtn")
    page.wait_for_url("**/leaderboard")
    assert page.get_by_text("Leaderboard").is_visible()
