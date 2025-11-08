// Canvas + ctx
const canvas = document.getElementById("gameCanvas");
const ctx = canvas.getContext("2d");

// Colors & layout
const brickColors = ["#FF6B6B","#FFB86B","#FFD56B","#8CE66B","#6BCBFF","#A16BFF"];
const startMessageYOffset = 40;

// Game state
let ballRadius = 10;
let x = canvas.width / 2;
let y = canvas.height - 30;
let dx = 2;
let dy = -2;
let paddleHeight = 10;
let paddleWidth = 75;
let paddleX = (canvas.width - paddleWidth) / 2;
let rightPressed = false;
let leftPressed = false;
let moving = false;
let gameWon = false;
let gameOver = false;

// Bricks
let initialBrickColumnCount = 8;
let brickRowCount = 6;
let defaultBrickWidth = 75;
let brickHeight = 20;
let brickPadding = 0;
let brickOffsetTop = 30;
let defaultOffsetLeft = 30;
let brickColumnCount = initialBrickColumnCount;
let brickWidth = defaultBrickWidth;
let brickOffsetLeft = defaultOffsetLeft;
let bricks = [];
let score = 0;
let totalBricks = 0;

// ----- Score modal elements -----
const scoreModal = document.getElementById("scoreModal");
const initialsInput = document.getElementById("initialsInput");
const finalScoreInput = document.getElementById("finalScoreInput");
const scoreForm = document.getElementById("scoreForm");
const cancelScoreBtn = document.getElementById("cancelScoreBtn");
const scoreError = document.getElementById("scoreError");

// Open submit dialog
function openScoreModal(currentScore) {
  finalScoreInput.value = currentScore;
  initialsInput.value = "";
  scoreError.style.display = "none";
  scoreModal.style.display = "flex";
  setTimeout(() => initialsInput.focus(), 0);
}

// Close dialog
function closeScoreModal() {
  scoreModal.style.display = "none";
  if (gameOver) resetGame();
}

function resetGame() {
  // don't re-open/close modal here
  gameOver = false;
  gameWon = false;
  moving = false;
  score = 0;
  dx = 2;
  dy = -2;
  // re-layout bricks and reset paddle/ball positions
  computeBrickLayout();
  x = paddleX + paddleWidth / 2;
  y = canvas.height - paddleHeight - ballRadius;
}

// close on Cancel or outside-click or Esc
cancelScoreBtn.addEventListener("click", closeScoreModal);
scoreModal.addEventListener("click", (e) => { if (e.target === scoreModal) closeScoreModal(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeScoreModal(); });

// submit → POST to /api/scores (same as before)
scoreForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const initials = (initialsInput.value || "").trim().toUpperCase();
  if (!/^[A-Z]{1,3}$/.test(initials)) { scoreError.style.display = "block"; return; }
  const payload = { initials, score: Number(finalScoreInput.value) };
  try {
    const res = await fetch("/api/scores", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error();
    window.location.href = "/leaderboard";
  } catch {
    scoreError.textContent = "Could not save score. Try again.";
    scoreError.style.display = "block";
  }
});

cancelScoreBtn.addEventListener("click", closeScoreModal); // close on Cancel and restart game -tested by Elena

// ----- Layout & game -----
function computeBrickLayout() {
  const minBrickWidth = 24;
  let cols = initialBrickColumnCount;
  let computedWidth = defaultBrickWidth;

  while (cols > 1) {
    const availableWidth = canvas.width - 2 * defaultOffsetLeft - (cols - 1) * brickPadding;
    computedWidth = Math.floor(availableWidth / cols);
    if (computedWidth >= minBrickWidth) break;
    cols--;
  }

  brickWidth = Math.min(computedWidth, defaultBrickWidth);
  brickColumnCount = cols;

  const totalBricksWidth = brickWidth * brickColumnCount + brickPadding * (brickColumnCount - 1);
  brickOffsetLeft = Math.floor((canvas.width - totalBricksWidth) / 2);

  bricks = [];
  for (let c = 0; c < brickColumnCount; c++) {
    bricks[c] = [];
    for (let r = 0; r < brickRowCount; r++) {
      bricks[c][r] = { x: 0, y: 0, status: 1 };
    }
  }

  totalBricks = brickRowCount * brickColumnCount;
  paddleX = (canvas.width - paddleWidth) / 2;
  if (!moving) x = paddleX + paddleWidth / 2;
}
computeBrickLayout();
window.addEventListener("resize", computeBrickLayout);

// Input handlers, start game on Space, move paddle with A/D or Arrow keys - tested by Elena
document.addEventListener("keydown", (e) => {
  if (e.code === "Space") { e.preventDefault(); moving = true; }
  else if (e.key === "Right" || e.key === "ArrowRight" || e.key.toLowerCase() === "d" || e.code === "KeyD") rightPressed = true;
  else if (e.key === "Left"  || e.key === "ArrowLeft"  || e.key.toLowerCase() === "a" || e.code === "KeyA") leftPressed = true;
});
document.addEventListener("keyup", (e) => {
  if (e.key === "Right" || e.key === "ArrowRight" || e.key.toLowerCase() === "d" || e.code === "KeyD") rightPressed = false;
  else if (e.key === "Left"  || e.key === "ArrowLeft"  || e.key.toLowerCase() === "a" || e.code === "KeyA") leftPressed = false;
});

// Drawing
function drawBall() {
  ctx.beginPath();
  ctx.arc(x, y, ballRadius, 0, Math.PI * 2);
  ctx.fillStyle = "#0095DD";
  ctx.fill();
  ctx.closePath();
}
function drawPaddle() {
  ctx.beginPath();
  ctx.rect(paddleX, canvas.height - paddleHeight, paddleWidth, paddleHeight);
  ctx.fillStyle = "#0095DD";
  ctx.fill();
  ctx.closePath();
}
function drawBricks() {
  for (let c = 0; c < brickColumnCount; c++) {
    for (let r = 0; r < brickRowCount; r++) {
      if (bricks[c][r].status === 1) {
        const brickX = c * (brickWidth + brickPadding) + brickOffsetLeft;
        const brickY = r * (brickHeight + brickPadding) + brickOffsetTop;
        bricks[c][r].x = brickX; bricks[c][r].y = brickY;

        ctx.beginPath();
        ctx.rect(brickX, brickY, brickWidth, brickHeight);
        ctx.fillStyle = brickColors[r % brickColors.length];
        ctx.fill();
        ctx.lineWidth = 1;
        ctx.strokeStyle = "black";
        ctx.stroke();
        ctx.closePath();
      }
    }
  }
}
// mark gameOver when player wins
function collisionDetection() { //Brick collision - tested by Elena
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  for (let c = 0; c < brickColumnCount; c++) {
    for (let r = 0; r < brickRowCount; r++) {
      const b = bricks[c][r];
      if (b.status !== 1) continue;

      const brickX = c * (brickWidth + brickPadding) + brickOffsetLeft;
      const brickY = r * (brickHeight + brickPadding) + brickOffsetTop;

      // check collision against the ball's next position to avoid tunneling
      const nextX = x + dx;
      const nextY = y + dy;

      const nearestX = clamp(nextX, brickX, brickX + brickWidth);
      const nearestY = clamp(nextY, brickY, brickY + brickHeight);

      const distX = nextX - nearestX;
      const distY = nextY - nearestY;

      if (distX * distX + distY * distY <= ballRadius * ballRadius) {
        // hit detected
        b.status = 0;
        score++;

        // choose reflection axis by relative overlap (handles edges vs faces)
        const brickCenterX = brickX + brickWidth / 2;
        const brickCenterY = brickY + brickHeight / 2;
        const relX = nextX - brickCenterX;
        const relY = nextY - brickCenterY;

        const normX = Math.abs(relX) / (brickWidth / 2);
        const normY = Math.abs(relY) / (brickHeight / 2);

        if (normX > normY) {
          dx = -dx; // hit on left/right face
        } else if (normY > normX) {
          dy = -dy; // hit on top/bottom face
        } else {
          // corner-ish hit — invert both to ensure bounce
          dx = -dx;
          dy = -dy;
        }

        // win condition
        if (score === totalBricks) {
          gameWon = true;
          moving = false;
          dx = 0;
          dy = 0;
          gameOver = true;
          openScoreModal(score);
        }
      }
    }
  }
}
function drawStartMessage() {
  if (!moving) {
    ctx.save();
    ctx.font = "20px Arial";
    ctx.fillStyle = "#030101";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("PRESS SPACE TO START", canvas.width / 2, canvas.height / 2 + startMessageYOffset);
    ctx.restore();
  }
}
function drawWinMessage() {
  if (gameWon) {
    ctx.save();
    ctx.font = "24px Arial";
    ctx.fillStyle = "#030101";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("YOU WIN, CONGRATULATIONS!", canvas.width / 2, canvas.height / 2);
    ctx.restore();
  }
}
function drawScore() {
  ctx.font = "16px Arial";
  ctx.fillStyle = "#030101";
  ctx.textAlign = "right";      // align text to the right edge
  ctx.textBaseline = "top";     // anchor to top edge
  ctx.fillText("Score: " + score, canvas.width - 8, 8);
  ctx.textAlign = "left";       // reset so other text (like messages) stays centered correctly
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  if (rightPressed && paddleX < canvas.width - paddleWidth) paddleX += 7;
  else if (leftPressed && paddleX > 0) paddleX -= 7;

  if (!moving && !gameWon) {
    x = paddleX + paddleWidth / 2;
    y = canvas.height - paddleHeight - ballRadius;
  }

  drawBricks(); drawBall(); drawPaddle(); drawScore(); drawStartMessage(); drawWinMessage();

  if (moving && !gameWon) {
    collisionDetection();
    // Wall collisions - tested by Elena
    if (x + dx > canvas.width - ballRadius || x + dx < ballRadius) dx = -dx;
    if (y + dy < ballRadius) dy = -dy;
    else if (y + dy > canvas.height - ballRadius) {
      if (x > paddleX && x < paddleX + paddleWidth) dy = -dy;
      else {
        moving = false; // game over
        gameOver = true;
        dx = 0; dy = 0; //stop ball movement
        openScoreModal(score); // <-- submit on loss too
      }
    }

    x += dx; y += dy;
  }

  requestAnimationFrame(draw);
}
draw();
