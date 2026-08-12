// ============================================================
// script.js — AI Content Generator Frontend
// Handles: API calls, UI updates, dark mode, history,
//          copy to clipboard, download TXT, word counter
// ============================================================

// ─── DOM References ──────────────────────────────────────────
const topicInput      = document.getElementById("topicInput");
const charCount       = document.getElementById("charCount");
const generateBtn     = document.getElementById("generateBtn");
const clearBtn        = document.getElementById("clearBtn");
const themeToggleBtn  = document.getElementById("themeToggleBtn");
const themeIcon       = document.getElementById("themeIcon");

const loadingSection  = document.getElementById("loadingSection");
const step1           = document.getElementById("step1");
const step2           = document.getElementById("step2");
const step3           = document.getElementById("step3");

const errorBanner     = document.getElementById("errorBanner");
const errorMessage    = document.getElementById("errorMessage");
const dismissError    = document.getElementById("dismissError");

const outputSection   = document.getElementById("outputSection");
const outputTopicName = document.getElementById("outputTopicName");
const blogOutput      = document.getElementById("blogOutput");
const linkedinOutput  = document.getElementById("linkedinOutput");
const summaryOutput   = document.getElementById("summaryOutput");

const blogWordCount      = document.getElementById("blogWordCount");
const linkedinWordCount  = document.getElementById("linkedinWordCount");
const summaryWordCount   = document.getElementById("summaryWordCount");

const downloadTxtBtn  = document.getElementById("downloadTxtBtn");
const historyList     = document.getElementById("historyList");
const clearHistoryBtn = document.getElementById("clearHistoryBtn");
const toast           = document.getElementById("toast");

// Suggestion chips
const suggestionChips = document.querySelectorAll(".suggestion-chip");

// Copy buttons (all cards)
const copyButtons = document.querySelectorAll(".copy-btn");

// ─── State ───────────────────────────────────────────────────
let currentData = null;          // Last generated content
let toastTimer  = null;          // Toast timeout reference
let loadingStepTimer = null;     // Loading step animation timer

// ─── API Base URL ─────────────────────────────────────────────
// Using relative path — works with Express serving the frontend
const API_BASE = "";

// ─── Dark / Light Mode ───────────────────────────────────────
/**
 * Reads saved theme from localStorage and applies it on page load.
 */
function initTheme() {
  const saved = localStorage.getItem("acg-theme") || "dark";
  document.documentElement.setAttribute("data-theme", saved);
  themeIcon.textContent = saved === "dark" ? "☀️" : "🌙";
}

/**
 * Toggles between dark and light mode.
 */
function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme");
  const next    = current === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("acg-theme", next);
  themeIcon.textContent = next === "dark" ? "☀️" : "🌙";
}

themeToggleBtn.addEventListener("click", toggleTheme);

// ─── Character Counter ────────────────────────────────────────
topicInput.addEventListener("input", () => {
  const len = topicInput.value.length;
  charCount.textContent = `${len}/200`;
  charCount.style.color = len > 180 ? "var(--warning)" : "var(--text-muted)";
});

// ─── Suggestion Chips ─────────────────────────────────────────
suggestionChips.forEach((chip) => {
  chip.addEventListener("click", () => {
    const topic = chip.getAttribute("data-topic");
    topicInput.value = topic;
    charCount.textContent = `${topic.length}/200`;
    topicInput.focus();
  });
});

// ─── Generate Content ─────────────────────────────────────────
/**
 * Main function: Sends topic to backend, shows results.
 */
async function generateContent() {
  const topic = topicInput.value.trim();

  // Validate input
  if (!topic) {
    showError("Please enter a topic before generating content.");
    topicInput.focus();
    return;
  }

  if (topic.length < 3) {
    showError("Topic is too short. Please enter at least 3 characters.");
    topicInput.focus();
    return;
  }

  // ── UI: Start loading state ───────────────────────────────
  setLoadingState(true);
  hideError();
  hideOutput();

  // Animate loading steps
  startLoadingStepAnimation();

  try {
    // ── API Call ─────────────────────────────────────────────
    const response = await fetch(`${API_BASE}/generate-content`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic }),
    });

    const data = await response.json();

    if (!response.ok || !data.success) {
      throw new Error(data.error || "Failed to generate content. Please try again.");
    }

    // ── Display Results ───────────────────────────────────────
    currentData = data;
    displayResults(data);

    // Add to history
    addToHistory(topic);

    showToast("✅ Content generated successfully!");

  } catch (error) {
    showError(error.message || "Network error. Make sure the backend server is running.");
    console.error("Generation error:", error);
  } finally {
    // ── UI: End loading state ─────────────────────────────────
    setLoadingState(false);
    clearLoadingStepAnimation();
  }
}

// ─── UI State Helpers ─────────────────────────────────────────

/** Toggles the loading spinner and disables the generate button. */
function setLoadingState(isLoading) {
  if (isLoading) {
    loadingSection.classList.remove("hidden");
    generateBtn.disabled = true;
    generateBtn.querySelector(".btn-text").textContent = "Generating…";
  } else {
    loadingSection.classList.add("hidden");
    generateBtn.disabled = false;
    generateBtn.querySelector(".btn-text").textContent = "Generate";
  }
}

/** Shows the output section and populates all cards. */
function displayResults(data) {
  outputSection.classList.remove("hidden");
  outputTopicName.textContent = data.topic;

  // Set text content for each card
  blogOutput.textContent     = data.blog;
  linkedinOutput.textContent = data.linkedin_post;
  summaryOutput.textContent  = data.summary;

  // Update word counts
  blogWordCount.textContent     = countWords(data.blog);
  linkedinWordCount.textContent = countWords(data.linkedin_post);
  summaryWordCount.textContent  = countWords(data.summary);

  // Smooth scroll to results
  outputSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

/** Hides the output section. */
function hideOutput() {
  outputSection.classList.add("hidden");
}

/** Shows error banner with a message. */
function showError(message) {
  errorMessage.textContent = message;
  errorBanner.classList.remove("hidden");
}

/** Hides the error banner. */
function hideError() {
  errorBanner.classList.add("hidden");
}

/** Counts words in a string. */
function countWords(text) {
  return text.trim().split(/\s+/).filter(Boolean).length;
}

// ─── Loading Step Animation ───────────────────────────────────
const steps = [step1, step2, step3];
let stepIndex = 0;

function startLoadingStepAnimation() {
  stepIndex = 0;
  steps.forEach((s) => { s.classList.remove("active", "done"); });
  steps[0].classList.add("active");

  loadingStepTimer = setInterval(() => {
    if (stepIndex < steps.length - 1) {
      steps[stepIndex].classList.remove("active");
      steps[stepIndex].classList.add("done");
      stepIndex++;
      steps[stepIndex].classList.add("active");
    }
  }, 5000); // Move to next step every 5 seconds
}

function clearLoadingStepAnimation() {
  if (loadingStepTimer) {
    clearInterval(loadingStepTimer);
    loadingStepTimer = null;
  }
}

// ─── Clear Button ─────────────────────────────────────────────
clearBtn.addEventListener("click", () => {
  topicInput.value = "";
  charCount.textContent = "0/200";
  hideOutput();
  hideError();
  currentData = null;
  topicInput.focus();
});

// ─── Error Dismiss ────────────────────────────────────────────
dismissError.addEventListener("click", hideError);

// ─── Generate on Enter Key ────────────────────────────────────
topicInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !generateBtn.disabled) {
    generateContent();
  }
});

// ─── Generate Button Click ────────────────────────────────────
generateBtn.addEventListener("click", generateContent);

// ─── Copy Buttons ─────────────────────────────────────────────
copyButtons.forEach((btn) => {
  btn.addEventListener("click", async () => {
    const targetId = btn.getAttribute("data-target");
    const targetEl = document.getElementById(targetId);

    if (!targetEl || !targetEl.textContent.trim()) {
      showToast("⚠️ Nothing to copy yet!");
      return;
    }

    try {
      await navigator.clipboard.writeText(targetEl.textContent);
      
      // Visual feedback on the button
      const label    = btn.querySelector(".copy-label");
      const origText = label.textContent;
      label.textContent = "Copied!";
      btn.classList.add("copied");

      setTimeout(() => {
        label.textContent = origText;
        btn.classList.remove("copied");
      }, 2000);

      showToast("📋 Copied to clipboard!");
    } catch (err) {
      showToast("❌ Failed to copy. Please copy manually.");
    }
  });
});

// ─── Download as TXT ─────────────────────────────────────────
downloadTxtBtn.addEventListener("click", () => {
  if (!currentData) {
    showToast("⚠️ Generate content first!");
    return;
  }

  const separator = "\n" + "─".repeat(60) + "\n";

  const content = [
    `AI CONTENT GENERATOR — GENERATED CONTENT`,
    `Topic: ${currentData.topic}`,
    `Generated on: ${new Date().toLocaleString()}`,
    separator,
    `📝 BLOG ARTICLE`,
    separator,
    currentData.blog,
    separator,
    `💼 LINKEDIN POST`,
    separator,
    currentData.linkedin_post,
    separator,
    `📋 SUMMARY`,
    separator,
    currentData.summary,
    separator,
    `Generated by AI Content Generator (Gemini AI)`,
  ].join("\n");

  // Create and trigger download
  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const url  = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href  = url;
  link.download = `${currentData.topic.replace(/[^a-z0-9]/gi, "_").toLowerCase()}_content.txt`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);

  showToast("📄 Downloaded as TXT!");
});

// ─── History (localStorage) ───────────────────────────────────
const HISTORY_KEY = "acg-history";
const MAX_HISTORY = 15;

/** Loads history from localStorage and renders the list. */
function loadHistory() {
  const items = getHistory();
  renderHistory(items);
}

/** Gets history array from localStorage. */
function getHistory() {
  try {
    return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
  } catch {
    return [];
  }
}

/** Adds a topic to the top of history. */
function addToHistory(topic) {
  let items = getHistory();

  // Remove duplicates (case-insensitive)
  items = items.filter((t) => t.toLowerCase() !== topic.toLowerCase());

  // Add to front
  items.unshift(topic);

  // Keep only the latest MAX_HISTORY items
  if (items.length > MAX_HISTORY) {
    items = items.slice(0, MAX_HISTORY);
  }

  localStorage.setItem(HISTORY_KEY, JSON.stringify(items));
  renderHistory(items);
}

/** Renders history items as clickable chips. */
function renderHistory(items) {
  if (!items.length) {
    historyList.innerHTML = `<p class="history-empty">No history yet. Generate some content to get started!</p>`;
    return;
  }

  historyList.innerHTML = items
    .map(
      (topic) => `
      <button class="history-item" data-topic="${escapeHtml(topic)}" title="Regenerate: ${escapeHtml(topic)}">
        <span class="history-item-dot"></span>
        ${escapeHtml(topic)}
      </button>
    `
    )
    .join("");

  // Attach click handlers to newly rendered history items
  historyList.querySelectorAll(".history-item").forEach((item) => {
    item.addEventListener("click", () => {
      const topic = item.getAttribute("data-topic");
      topicInput.value = topic;
      charCount.textContent = `${topic.length}/200`;
      topicInput.scrollIntoView({ behavior: "smooth" });
      topicInput.focus();
    });
  });
}

/** Clears all history. */
clearHistoryBtn.addEventListener("click", () => {
  localStorage.removeItem(HISTORY_KEY);
  renderHistory([]);
  showToast("🗑 History cleared.");
});

/** Escapes HTML to prevent XSS. */
function escapeHtml(text) {
  const div = document.createElement("div");
  div.appendChild(document.createTextNode(text));
  return div.innerHTML;
}

// ─── Toast Notification ───────────────────────────────────────
/**
 * Shows a toast message for 3 seconds.
 * @param {string} message - Message to display
 */
function showToast(message) {
  toast.textContent = message;
  toast.classList.remove("hidden");

  // Clear existing timer if any
  if (toastTimer) clearTimeout(toastTimer);

  toastTimer = setTimeout(() => {
    toast.classList.add("hidden");
  }, 3000);
}

// ─── Initialize ───────────────────────────────────────────────
initTheme();   // Apply saved theme
loadHistory(); // Load & render history
topicInput.focus(); // Auto-focus input on load
