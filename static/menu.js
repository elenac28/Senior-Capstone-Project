
(function () {
  const GIF_URL = "/static/start.gif"; // put your GIF here

  // --- build overlay ---
  const overlay = document.createElement("div");
  overlay.id = "start-menu-overlay";
  overlay.innerHTML = `
  <div class="menu-card">
    <img class="menu-gif" src="${GIF_URL}" alt="Breakout preview" />
    <h1 class="menu-title">Break Out</h1>
    <p class="menu-line">A/D or Arrow Keys to move</p>
    <p class="menu-line">Press <b>SPACE</b> to start</p>
    
    <div class="menu-buttons">
      <button id="startBtn" class="menu-start">Start</button>
      <button id="howToBtn" class="menu-secondary">How to Play</button>
      <button id="leaderBtn" class="menu-secondary">Leaderboard</button>
    </div>
  </div>
`;
  document.addEventListener("DOMContentLoaded", () => {
    document.body.appendChild(overlay);
  });

  // --- intercept game inputs while menu is open ---
  let menuOpen = true;
  const blockKeysIfOpen = (e) => {
    if (!menuOpen) return;
    const blocked = ["Space","ArrowLeft","ArrowRight","KeyA","KeyD","ArrowUp","KeyW"];
    if (blocked.includes(e.code)) {
      e.preventDefault();
      e.stopPropagation();
      e.stopImmediatePropagation();
    }
  };
  window.addEventListener("keydown", blockKeysIfOpen, true);
  window.addEventListener("keyup", blockKeysIfOpen, true);

  // --- start function ---
  function startGameFromMenu() {
    if (!menuOpen) return;
    menuOpen = false;
    overlay.remove();

    // Synthesize a Space key press so the existing keyDownHandler sets moving=true
    const down = new KeyboardEvent("keydown", { key: " ", code: "Space", keyCode: 32, which: 32, bubbles: true });
    const up   = new KeyboardEvent("keyup",   { key: " ", code: "Space", keyCode: 32, which: 32, bubbles: true });
    document.dispatchEvent(down);
    document.dispatchEvent(up);
  }

  // Button click
document.addEventListener("click", (e) => {
  if (e.target && e.target.id === "startBtn") startGameFromMenu();
  if (e.target && e.target.id === "howToBtn") window.location.href = "/instructions";
  if (e.target && e.target.id === "leaderBtn") window.location.href = "/leaderboard";
});
  // Allow starting via Space while menu is visible
  window.addEventListener("keydown", (e) => {
    if (menuOpen && e.code === "Space") {
      e.preventDefault();
      startGameFromMenu();
    }
  }, true);
})();
