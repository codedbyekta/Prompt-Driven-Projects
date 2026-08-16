# RuleLens — Intelligent Policy & Rule Explainer

**RuleLens** is a Retrieval-Augmented Generation (RAG) web application designed to help users understand complex rulebooks, policies, guidelines, regulations, and eligibility documents.

Instead of relying on an LLM's general knowledge or risking hallucinations, RuleLens indexes uploaded documents into **ChromaDB**, retrieves exact text passages based on semantic vector search, and uses **Gemini AI** to deliver grounded explanations, exact source evidence citations, and a clear **Rule Impact** classification verdict.

---

## 📌 Problem Statement

Rulebooks, hackathon guidelines, company policies, and official regulations are often long, legally complex, and tedious to navigate. Participants and employees struggle to find specific clauses (e.g., *"Can I submit code I wrote before the event?"* or *"Are third-party APIs allowed?"*). Generic AI chatbots frequently invent rules (hallucination) or give unreliable answers because they lack access to the exact document context.

## 💡 Solution

RuleLens solves this by combining deterministic vector search with Gemini LLM generation:
1. **Document Parsing**: Extracts text page-by-page from PDFs and TXT documents.
2. **Chunking & Metadata**: Splits text into 700–1000 character sentence-aware chunks while preserving document name and page number.
3. **Vector Database**: Embeds chunks using Google GenAI SDK (`text-embedding-004`) and indexes them into **ChromaDB**.
4. **Context Retrieval**: Retrieves top relevant chunks for every user query.
5. **Grounded Generation**: Gemini generates answers **only** using the retrieved context and explicitly refuses unanswerable queries.
6. **Rule Impact Verdict**: Automatically classifies the rule impact into one of 5 distinct categories.

---

## 🏗️ Architecture Diagram

```
                 +-------------------------------------------------+
                 |             User Upload (PDF / TXT)             |
                 +-------------------------------------------------+
                                          |
                                          v
                 +-------------------------------------------------+
                 |  Document Processor (PyMuPDF / Page Extraction)  |
                 +-------------------------------------------------+
                                          |
                                          v
                 +-------------------------------------------------+
                 |   Sentence-Aware Chunking (~850 chars + overlap) |
                 +-------------------------------------------------+
                                          |
                                          v
                 +-------------------------------------------------+
                 |   Gemini Embedder (google-genai text-embedding)  |
                 +-------------------------------------------------+
                                          |
                                          v
                 +-------------------------------------------------+
                 |          ChromaDB Local Vector Storage          |
                 +-------------------------------------------------+
                                          ^
                                          | (Cosine Similarity)
User Question ---> [ Embedding ] ---------+
                                          |
                                          v
                 +-------------------------------------------------+
                 |  Top 3-5 Relevant Context Chunks + Page Metadata |
                 +-------------------------------------------------+
                                          |
                                          v
                 +-------------------------------------------------+
                 |       Grounded Gemini LLM (gemini-2.5-flash)     |
                 +-------------------------------------------------+
                                          |
                                          v
                 +-------------------------------------------------+
                 |  Grounded Answer + Rule Impact + Evidence Cards |
                 +-------------------------------------------------+
```

---

## 🛠️ Technologies Used

* **Language & Framework**: Python 3.10+, Streamlit
* **LLM Engine**: Gemini API via `google-genai` Python SDK (`gemini-2.5-flash`)
* **Embeddings**: Gemini Embedding Model (`text-embedding-004`)
* **Vector Database**: ChromaDB (Persistent local storage)
* **PDF & Text Processing**: PyMuPDF (`pymupdf`), `python-dotenv`

---

## 🚦 Rule Impact Classification

RuleLens classifies every answer into one of 5 strict categories:

| Rule Impact Badge | Meaning |
| :--- | :--- |
| ✅ **Allowed** | Action is unconditionally permitted by the rules. |
| ⚠️ **Allowed with Conditions** | Action is permitted only under specific criteria, rules, or disclosures. |
| ❌ **Not Allowed** | Action is strictly prohibited or forbidden. |
| ℹ️ **Information Only** | Factual query regarding deadlines, processes, or logistics. |
| ❓ **Not Enough Information** | Information is absent from uploaded documents (hallucination refused). |

---

## 🧪 RAG Evaluation

Below is a benchmark evaluation of RuleLens using the bundled `sample_hackathon_rules.txt` document:

| # | User Question | Retrieved Evidence | Generated Answer | Expected / Ground-Truth Answer | Grounding Verified? |
| :-: | :--- | :--- | :--- | :--- | :-: |
| **1** | *"Can I submit code that I wrote before the hackathon?"* | **sample_hackathon_rules.txt — Page 2**<br>*"Submitting projects that were fully or substantially built prior to the hackathon kickoff is strictly prohibited. However, participants are permitted to use standard open-source starter templates..."* | Pre-existing projects built prior to the kickoff are strictly prohibited. However, standard open-source starter templates and boilerplate code are allowed if disclosed in the README. | Substantially pre-built projects are not allowed. Only open-source boilerplate/templates disclosed in the README are permitted. | ✅ **YES**<br>(`Not Allowed` / `Allowed with Conditions`) |
| **2** | *"Are external APIs allowed?"* | **sample_hackathon_rules.txt — Page 3**<br>*"Participants are encouraged to use public and commercial APIs, third-party cloud services... MUST be clearly disclosed in the project submission form."* | Yes, external commercial and public APIs are permitted, provided that all third-party APIs used are clearly disclosed in the submission form. | External APIs are allowed, but they must be explicitly disclosed in the submission form. | ✅ **YES**<br>(`Allowed with Conditions`) |
| **3** | *"What is the maximum team size?"* | **sample_hackathon_rules.txt — Page 1**<br>*"Team Size: Teams must consist of minimum 1 and maximum 4 participants. No participant may belong to more than one team."* | The maximum team size is 4 participants (minimum 1, maximum 4). | Maximum 4 participants per team. | ✅ **YES**<br>(`Information Only`) |
| **4** | *"What happens if I submit after the deadline?"* | **sample_hackathon_rules.txt — Page 4**<br>*"Submissions made within a 15-minute grace period (up to 5:15 PM EST) will incur a 10% total score penalty. Any submission received after 5:15 PM EST will be automatically rejected..."* | Submissions made within the 15-minute grace period receive a 10% score penalty. Submissions after 5:15 PM EST are automatically rejected and disqualified. | 15-min grace period has a 10% penalty; submissions after 5:15 PM EST are disqualified. | ✅ **YES**<br>(`Allowed with Conditions`) |
| **5** | *"Can I use AI coding tools like Copilot?"* | **sample_hackathon_rules.txt — Page 3**<br>*"AI coding tools, LLMs (e.g., Gemini, ChatGPT, Claude), and code autocompletion tools... are allowed for assistance. However, all AI-generated code... must be reviewed and disclosed..."* | AI tools like Copilot and LLMs are allowed for code assistance, but all AI-generated code must be reviewed and disclosed in the AI Usage section. | AI coding tools are allowed for assistance provided they are disclosed in the submission. | ✅ **YES**<br>(`Allowed with Conditions`) |
| **6** | *"What is the cash prize for the first place winner?"* | **No Relevant Chunks Found**<br>*(Cosine distance > 0.82 threshold)* | I couldn't find enough information about this in the uploaded documents. | Prize money details are not mentioned in the rulebook; system must refuse to hallucinate. | ✅ **YES**<br>(`Not Enough Information`) |

---

## 💻 How to Run

### 1. Clone & Set Up Virtual Environment

```bash
# Navigate to project directory
cd "d:\document\antigravity project"

# Create Python virtual environment
python -m venv venv

# Activate on Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# Activate on Windows (CMD):
.\venv\Scripts\activate.bat
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Gemini API Key

Copy `.env.example` to `.env` and enter your Gemini API Key:

```bash
cp .env.example .env
```

Edit `.env`:
```ini
GEMINI_API_KEY=AIzaSyBz-drFfn2upfnDxJECDB-K-FZPsBqs_ro
GEMINI_LLM_MODEL=gemini-3.6-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-2
```

### 4. Run the Streamlit Application

```bash
streamlit run app.py
```

Open your browser at `http://localhost:8501`.

---

## ⚠️ Limitations & Disclaimer

* **Document Dependent**: Answers depend entirely on the completeness and formatting of uploaded PDF/TXT files.
* **Text Extraction**: Scanned PDF images without OCR text layers cannot be read by standard text extractors.
* **Not Legal Advice**: RuleLens is an AI document explainer and educational mini project. It does not constitute binding legal, financial, or regulatory counsel.
