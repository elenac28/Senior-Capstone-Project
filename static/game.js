const canvas = document.getElementById("myCanvas");
const ctx = canvas.getContext("2d");
const brickColors = [
  "#FF6B6B",
  "#FFB86B",
  "#FFD56B",
  "#8CE66B",
  "#6BCBFF",
  "#A16BFF",
];
const startMessageYOffset = 40;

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
let moving = false; // ball is stationary until space is pressed
let gameWon = false;

// brick layout defaults (these can be adjusted)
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



// compute a layout that fits the canvas and center it
function computeBrickLayout() {
  const minBrickWidth = 24; // avoid bricks becoming too small
  let cols = initialBrickColumnCount;
  let computedWidth = defaultBrickWidth;

  // Try to fit initial columns; if bricks would be too narrow, reduce columns
  while (cols > 1) {
    const availableWidth = canvas.width - 2 * defaultOffsetLeft - (cols - 1) * brickPadding;
    computedWidth = Math.floor(availableWidth / cols);
    if (computedWidth >= minBrickWidth) break;
    cols--;
  }

  // Cap width to default so bricks don't become unnecessarily large
  brickWidth = Math.min(computedWidth, defaultBrickWidth);
  brickColumnCount = cols;

  // Recompute offsetLeft to center the bricks exactly
  const totalBricksWidth = brickWidth * brickColumnCount + brickPadding * (brickColumnCount - 1);
  brickOffsetLeft = Math.floor((canvas.width - totalBricksWidth) / 2);

  // Rebuild bricks array with the new column count / width
  bricks = [];
  for (let c = 0; c < brickColumnCount; c++) {
    bricks[c] = [];
    for (let r = 0; r < brickRowCount; r++) {
      bricks[c][r] = { x: 0, y: 0, status: 1 };
    }
  }

  totalBricks = brickRowCount * brickColumnCount;

  // Recenter paddle and ball horizontally
  paddleX = (canvas.width - paddleWidth) / 2;
  if (!moving) {
    x = paddleX + paddleWidth / 2;
  }
}

// initialize layout now
computeBrickLayout();

// recompute on resize (if canvas size changes)
window.addEventListener("resize", () => {
  computeBrickLayout();
});

document.addEventListener("keydown", keyDownHandler, false);
document.addEventListener("keyup", keyUpHandler, false);

function keyDownHandler(e) {
  if (e.code === "Space") {
    e.preventDefault();
    moving = true;
  } else if (
    e.key === "Right" ||
    e.key === "ArrowRight" ||
    e.key.toLowerCase() === "d" ||
    e.code === "KeyD"
  ) {
    rightPressed = true;
  } else if (
    e.key === "Left" ||
    e.key === "ArrowLeft" ||
    e.key.toLowerCase() === "a" ||
    e.code === "KeyA"
  ) {
    leftPressed = true;
  }
}

function keyUpHandler(e) {
  if (
    e.key === "Right" ||
    e.key === "ArrowRight" ||
    e.key.toLowerCase() === "d" ||
    e.code === "KeyD"
  ) {
    rightPressed = false;
  } else if (
    e.key === "Left" ||
    e.key === "ArrowLeft" ||
    e.key.toLowerCase() === "a" ||
    e.code === "KeyA"
  ) {
    leftPressed = false;
  }
}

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
        let brickX = c * (brickWidth + brickPadding) + brickOffsetLeft;
        let brickY = r * (brickHeight + brickPadding) + brickOffsetTop;
        bricks[c][r].x = brickX;
        bricks[c][r].y = brickY;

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

function collisionDetection() {
  for (let c = 0; c < brickColumnCount; c++) {
    for (let r = 0; r < brickRowCount; r++) {
      let b = bricks[c][r];
      if (b.status === 1) {
        if (
          x > b.x &&
          x < b.x + brickWidth &&
          y > b.y &&
          y < b.y + brickHeight
        ) {
          dy = -dy;
          b.status = 0;
          score++;
          if (score === totalBricks) {
            gameWon = true;
            moving = false; // stop ball movement
            dx = 0;
            dy = 0;
          }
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
  ctx.fillText("Score: " + score, 8, 20);
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  // move paddle from input
  if (rightPressed && paddleX < canvas.width - paddleWidth) paddleX += 7;
  else if (leftPressed && paddleX > 0) paddleX -= 7;

  // if not moving, keep the ball on the paddle
  if (!moving) {
    x = paddleX + paddleWidth / 2;
    y = canvas.height - paddleHeight - ballRadius;
  }

  drawBricks();
  drawBall();
  drawPaddle();
  drawScore();
  drawStartMessage();
  drawWinMessage();

  if (moving) {
    collisionDetection();

    if (x + dx > canvas.width - ballRadius || x + dx < ballRadius) dx = -dx;
    if (y + dy < ballRadius) dy = -dy;
    else if (y + dy > canvas.height - ballRadius) {
      if (x > paddleX && x < paddleX + paddleWidth) dy = -dy;
      else document.location.reload(); // restart
    }

    x += dx;
    y += dy;
  }

  requestAnimationFrame(draw);
}

draw();