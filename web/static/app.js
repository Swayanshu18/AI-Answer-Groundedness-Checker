const referenceEl = document.getElementById("reference");
const answerEl = document.getElementById("answer");
const loadSampleBtn = document.getElementById("load-sample");
const runCheckBtn = document.getElementById("run-check");
const formErrorEl = document.getElementById("form-error");
const resultsListEl = document.getElementById("results-list");
const resultsPlaceholderEl = document.getElementById("results-placeholder");
const summaryEl = document.getElementById("summary");

function hideError() {
  formErrorEl.hidden = true;
  formErrorEl.textContent = "";
}

function showError(message) {
  formErrorEl.hidden = false;
  formErrorEl.textContent = message;
}

function renderSummary(summary) {
  summaryEl.innerHTML = "";
  const order = ["SUPPORTED", "PARTIALLY_SUPPORTED", "NOT_SUPPORTED"];
  for (const key of order) {
    if (!summary[key]) continue;
    const li = document.createElement("li");
    li.textContent = `${key.replace(/_/g, " ")}: ${summary[key]}`;
    summaryEl.appendChild(li);
  }
  summaryEl.hidden = summaryEl.children.length === 0;
}

function renderResults(results) {
  resultsListEl.innerHTML = "";
  for (const item of results) {
    const li = document.createElement("li");
    li.className = "result-card";
    li.dataset.verdict = item.verdict;
    li.innerHTML = `
      <span class="verdict-tag">${item.verdict.replace(/_/g, " ")}</span>
      <p class="claim-text">${escapeHtml(item.claim)}</p>
      <p class="explanation">${escapeHtml(item.explanation)}</p>
      <p class="score">Overlap score: ${item.score.toFixed(2)}</p>
    `;
    resultsListEl.appendChild(li);
  }
  resultsPlaceholderEl.hidden = results.length > 0;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

loadSampleBtn.addEventListener("click", async () => {
  hideError();
  try {
    const res = await fetch("/api/examples");
    if (!res.ok) throw new Error("Could not load sample");
    const data = await res.json();
    referenceEl.value = data.reference;
    answerEl.value = data.answer;
  } catch {
    showError("Failed to load sample data.");
  }
});

runCheckBtn.addEventListener("click", async () => {
  hideError();
  runCheckBtn.disabled = true;
  try {
    const res = await fetch("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        reference: referenceEl.value,
        answer: answerEl.value,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      showError(data.error || "Check failed.");
      return;
    }
    renderSummary(data.summary);
    renderResults(data.results);
  } catch {
    showError("Network error. Is the server running?");
  } finally {
    runCheckBtn.disabled = false;
  }
});