async function loadScores() {
    const listEl = document.getElementById("scoreList");

    try {
        const res = await fetch("/api/scores");
        const scores = await res.json();

        listEl.innerHTML = "";

        if (scores.length === 0) {
            const li = document.createElement("li");
            li.textContent = "No scores yet.";
            listEl.appendChild(li);
            return;
        }

        scores.forEach(entry => {
            const li = document.createElement("li");
            li.textContent = `${entry.player} — ${entry.score} pts`;
            listEl.appendChild(li);
        });
    } catch (err) {
        listEl.innerHTML = "";
        const li = document.createElement("li");
        li.textContent = "Error loading scores.";
        listEl.appendChild(li);
    }
}

loadScores();
