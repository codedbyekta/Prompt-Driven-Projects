// ============================================================
// server.js — AI Content Generator Backend
// Tech: Node.js + Express.js + Google Gemini API
// Endpoint: POST /generate-content
// ============================================================

require("dotenv").config(); // Load environment variables from .env

const express = require("express");
const cors = require("cors");
const path = require("path");
const { GoogleGenerativeAI } = require("@google/generative-ai");

// ─── App Setup ───────────────────────────────────────────────
const app = express();
const PORT = process.env.PORT || 5000;

// Middleware
app.use(cors());                          // Allow cross-origin requests
app.use(express.json());                  // Parse JSON request bodies
app.use(express.static("public"));        // Serve frontend files from /public

// ─── Gemini AI Initialization ────────────────────────────────
const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);
const model = genAI.getGenerativeModel({ model: "gemini-3.6-flash" });

// ─── Helper: Call Gemini with Retry Logic ────────────────────
/**
 * Sends a prompt to the Gemini model.
 * Retries up to `maxRetries` times on failure.
 * @param {string} prompt - The prompt text to send
 * @param {number} maxRetries - Maximum retry attempts (default: 3)
 * @returns {Promise<string>} - Generated text response
 */
async function callGemini(prompt, maxRetries = 3) {
  let lastError;

  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      const result = await model.generateContent(prompt);
      const text = result.response.text();
      return text.trim();
    } catch (error) {
      lastError = error;
      console.warn(`⚠️  Gemini attempt ${attempt} failed: ${error.message}`);

      // Wait before retrying (exponential backoff: 1s, 2s, 4s)
      if (attempt < maxRetries) {
        await new Promise((res) => setTimeout(res, 1000 * attempt));
      }
    }
  }

  // All retries exhausted
  throw new Error(`Gemini API failed after ${maxRetries} attempts: ${lastError.message}`);
}

// ─── POST /generate-content ──────────────────────────────────
/**
 * Main API endpoint to generate Blog, LinkedIn Post & Summary
 * 
 * Request body: { "topic": "Future of AI" }
 * Response:     { "success": true, "blog": "...", "linkedin_post": "...", "summary": "..." }
 */
app.post("/generate-content", async (req, res) => {
  try {
    const { topic } = req.body;

    // ── Input Validation ──────────────────────────────────────
    if (!topic || typeof topic !== "string" || topic.trim() === "") {
      return res.status(400).json({
        success: false,
        error: "Topic is required and must be a non-empty string.",
      });
    }

    const cleanTopic = topic.trim();
    console.log(`\n📝 Generating content for topic: "${cleanTopic}"`);

    // ── STEP 1: Generate Blog Article ─────────────────────────
    const blogPrompt = `
Write a professional, SEO-friendly 700-word blog article on the topic: "${cleanTopic}"

Requirements:
- Use a compelling headline as the title
- Include an engaging introduction paragraph
- Write 4-5 well-structured body sections with subheadings
- Use clear, informative language suitable for a general audience
- End with a strong conclusion paragraph
- Do NOT include markdown symbols like **, ##, or * in the output
- Write in plain readable paragraphs
- Total length: approximately 700 words
    `.trim();

    console.log("   🤖 Step 1/3: Generating blog...");
    const blog = await callGemini(blogPrompt);

    // ── STEP 2: Convert Blog to LinkedIn Post ─────────────────
    const linkedinPrompt = `
Convert the following blog article into an engaging LinkedIn post.

Requirements:
- Start with a powerful hook line that grabs attention
- Use relevant emojis throughout (but not excessively)
- Break into short, scannable paragraphs (1-2 lines each)
- Include 3 key insights or takeaways as bullet points
- End with a thought-provoking question or strong call-to-action (CTA)
- Finish with 5-7 relevant hashtags
- Maximum 300 words
- Write in a professional yet conversational tone

Blog Article:
${blog}
    `.trim();

    console.log("   🤖 Step 2/3: Generating LinkedIn post...");
    const linkedin_post = await callGemini(linkedinPrompt);

    // ── STEP 3: Generate Summary ──────────────────────────────
    const summaryPrompt = `
Summarize the following blog article in exactly 3 concise, professional sentences.

Requirements:
- Each sentence should capture a distinct key point from the article
- Write in clear, simple language
- Keep it factual and informative
- No bullet points — just 3 flowing sentences

Blog Article:
${blog}
    `.trim();

    console.log("   🤖 Step 3/3: Generating summary...");
    const summary = await callGemini(summaryPrompt);

    // ── Success Response ──────────────────────────────────────
    console.log(`✅ Content generation complete for: "${cleanTopic}"\n`);

    return res.status(200).json({
      success: true,
      topic: cleanTopic,
      blog,
      linkedin_post,
      summary,
    });

  } catch (error) {
    // ── Error Handling ────────────────────────────────────────
    console.error("❌ Error generating content:", error.message);

    return res.status(500).json({
      success: false,
      error: error.message || "An unexpected error occurred. Please try again.",
    });
  }
});

// ─── Health Check ─────────────────────────────────────────────
app.get("/health", (req, res) => {
  res.json({ status: "OK", message: "AI Content Generator API is running 🚀" });
});

// ─── Catch-All: Serve Frontend for Unknown Routes ─────────────
app.get("*", (req, res) => {
  res.sendFile(path.join(__dirname, "public", "index.html"));
});

// ─── Start Server ─────────────────────────────────────────────
app.listen(PORT, () => {
  console.log(`\n🚀 AI Content Generator API running at http://localhost:${PORT}`);
  console.log(`📡 POST /generate-content  — Main content generation endpoint`);
  console.log(`💚 GET  /health            — Health check endpoint\n`);
});
