# AI Content Generator API System

A full-stack mini project that uses **Google Gemini AI** to generate professional blog articles, LinkedIn posts, and concise summaries — all from a single topic input.

---

## 📸 Features

- **Blog Article** — 700-word professional SEO-friendly article
- **LinkedIn Post** — Engaging post with emojis, hook & CTA
- **Summary** — 3-line concise professional overview
- **Copy to Clipboard** — One-click copy for each section
- **Download as TXT** — Export all outputs as a text file
- **Dark / Light Mode** — Toggle with one click
- **Topic History** — Last 15 generated topics saved locally
- **Quick Suggestions** — One-click example topics
- **Retry Logic** — Backend retries Gemini API up to 3 times
- **Fully Responsive** — Works on mobile and desktop

---

## 📁 Folder Structure

```
AI-Content-Generator/
├── public/
│   ├── index.html       ← Frontend UI
│   ├── style.css        ← All styles (dark/light, responsive)
│   └── script.js        ← Frontend logic (API, copy, download, history)
├── server.js            ← Express backend + Gemini API integration
├── package.json         ← Node.js dependencies
├── .env                 ← Your API key (NOT committed to git)
├── .env.example         ← Template for .env
└── README.md            ← This file
```

---

## ⚙️ Tech Stack

| Layer     | Technology                     |
|-----------|-------------------------------|
| Frontend  | HTML5, CSS3, Vanilla JS        |
| Backend   | Node.js + Express.js           |
| AI Model  | Google Gemini 1.5 Flash API    |
| Styling   | Custom CSS (Glassmorphism)     |

---

## 🚀 Setup & Installation

### Prerequisites
- Node.js v18 or higher — [Download here](https://nodejs.org/)
- A free Google Gemini API key — [Get it here](https://aistudio.google.com/app/apikey)

---

### Step 1 — Clone / Download the Project

```bash
cd "d:\document\Assignment 2 Onlineclass\AI-Content-Generator"
```

### Step 2 — Install Dependencies

```bash
npm install
```

### Step 3 — Configure Environment Variables

Copy the example env file:

```bash
copy .env.example .env
```

Open `.env` and add your Gemini API key:

```
GEMINI_API_KEY=your_actual_api_key_here
PORT=5000
```

### Step 4 — Start the Server

```bash
npm start
```

Or with auto-reload during development:

```bash
npm run dev
```

### Step 5 — Open the App

Open your browser and visit:

```
http://localhost:5000
```

---

## 📡 API Documentation

### `POST /generate-content`

Generates a blog article, LinkedIn post, and summary for a given topic.

**Request Body:**
```json
{
  "topic": "Future of Artificial Intelligence"
}
```

**Success Response (200):**
```json
{
  "success": true,
  "topic": "Future of Artificial Intelligence",
  "blog": "Full 700-word article...",
  "linkedin_post": "Engaging LinkedIn post with emojis...",
  "summary": "3-line professional summary..."
}
```

**Error Response (400):**
```json
{
  "success": false,
  "error": "Topic is required and must be a non-empty string."
}
```

**Error Response (500):**
```json
{
  "success": false,
  "error": "Gemini API failed after 3 attempts: ..."
}
```

---

### `GET /health`

Checks if the server is running.

**Response:**
```json
{
  "status": "OK",
  "message": "AI Content Generator API is running 🚀"
}
```

---

## 🧪 Testing with Postman

1. Import `postman/AI_Content_Generator.postman_collection.json` into Postman
2. Set base URL to `http://localhost:5000`
3. Run the `POST /generate-content` request

---

## 🔑 Getting Your Gemini API Key (Free)

1. Go to [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click **"Create API Key"**
4. Copy the key and paste it in your `.env` file

---

## 📦 Dependencies

```json
{
  "express": "^4.18.2",
  "cors": "^2.8.5",
  "dotenv": "^16.4.5",
  "@google/generative-ai": "^0.21.0",
  "nodemon": "^3.1.0"
}
```

---

## 💡 Prompt Engineering Logic

| Output         | Prompt Strategy                                               |
|----------------|---------------------------------------------------------------|
| Blog Article   | Professional SEO 700-word article with sections & conclusion |
| LinkedIn Post  | Hook + emojis + 3 key insights + CTA + hashtags (≤300 words) |
| Summary        | Exactly 3 concise professional sentences                     |

---

## 🛡️ Error Handling

- Frontend validates empty input before sending request
- Backend validates topic field (type + length)
- Gemini API calls are retried up to 3 times with exponential backoff
- All errors return structured JSON with descriptive messages
- Frontend displays friendly error banners

---

## 📄 License

MIT — Free to use for educational and personal projects.
