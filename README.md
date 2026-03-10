# 🎓 Adaptive Diagnostic Engine
### GRE-Style 1D Adaptive Testing — Powered by IRT + Claude AI

---

## What This Project Does

This system determines a student's GRE proficiency by dynamically selecting questions based on their previous answers. It gets harder when you answer correctly, easier when you don't — just like a real adaptive exam. At the end, an AI (Claude) reads your performance and generates a personalised 3-step study plan targeting your exact weaknesses.

---

## Project Structure

```
adaptive_engine/
├── main.py           → FastAPI backend (all API endpoints)
├── models.py         → Data schemas (Question, UserSession, API models)
├── database.py       → MongoDB async connection (Motor)
├── algorithm.py      → IRT 1PL model + next-question selector
├── ai_insights.py    → Anthropic Claude API — study plan generator
├── seed.py           → Seeds MongoDB with 20 GRE questions
├── index.html        → Student-facing frontend (open in browser)
├── requirements.txt  → Python dependencies
├── .env              → Environment config (provided separately)
└── README.md         → This file
```

---

## Prerequisites

Before running, make sure you have:

- ✅ Python 3.11 or higher → [python.org/downloads](https://www.python.org/downloads)
- ✅ MongoDB Compass → [mongodb.com/products/compass](https://www.mongodb.com/products/compass)

---

## How to Run the Project

### Step 1 — Install Python dependencies

Open a terminal inside the project folder and run:

```bash
pip install -r requirements.txt
```

---

### Step 2 — Place the `.env` file

Put the `.env` file (sent to you separately) directly into the `adaptive_engine` folder. No edits needed — it's ready to go.

---

### Step 3 — Start MongoDB

Open **MongoDB Compass** and connect using:

```
mongodb://localhost:27017
```

Click **Save & Connect**. That's all — just keep it open.

---

### Step 4 — Seed the database

This inserts 20 GRE-style questions into MongoDB. Only needs to be done **once**:

```bash
python seed.py
```

Expected output:
```
[seed] Inserted 20 questions successfully.
```

You can verify this in MongoDB Compass — you'll see a new database called `adaptive_engine` with a `questions` collection.

---

### Step 5 — Start the backend server

```bash
uvicorn main:app --reload --port 8000
```

Expected output:
```
INFO: Uvicorn running on http://127.0.0.1:8000
INFO: Application startup complete.
```

Keep this terminal open while using the app.

---

## Accessing the App — Two Sides

### 🧑‍🎓 Student Side (User Frontend)

**Double-click `index.html`** to open it in your browser.

> Make sure the backend server (Step 5) is running first.

The student experience has 3 screens:

| Screen | What happens |
|--------|-------------|
| **Welcome** | Click "Begin Diagnostic" to start a session |
| **Testing** | Answer 10 adaptive questions — difficulty adjusts in real-time |
| **Results** | See your score and a personalised AI-generated study plan |

No JSON, no technical jargon — just clean questions and answers.

---

### 🛠️ Admin Side (Developer / Debugger)

Open your browser and go to:

```
http://localhost:8000/docs
```

This is the full **Swagger UI** — call any endpoint manually, inspect raw responses, and debug sessions. Use this to verify the database is working or check a student's session state.

---

## API Documentation

**Base URL:** `http://localhost:8000`

---

#### `GET /health`
Checks if the server and database are connected.

```json
{ "status": "ok", "db_connected": true }
```

---

#### `POST /session/start`
Creates a new test session with a baseline ability score of 0.5.

```json
{
  "session_id": "bfcf0f2c-dd03-4b50-b681-1732f0f56647",
  "message": "Session started."
}
```

---

#### `GET /next-question?session_id=...`
Returns the best-fit next question based on the student's current ability.

```json
{
  "question_number": 1,
  "question": {
    "text": "Which word best describes someone who is GARRULOUS?",
    "options": { "A": "Taciturn", "B": "Loquacious", "C": "Reticent", "D": "Laconic" },
    "difficulty": 0.5,
    "topic": "Vocabulary"
  },
  "current_ability_theta": 0.5
}
```

---

#### `POST /submit-answer`
Submits the student's answer, updates their IRT ability score, and checks if the test is complete.

**Request:**
```json
{
  "session_id": "bfcf0f2c-...",
  "question_id": "69af6ff24e0f8bc86c216e62",
  "selected_answer": "B"
}
```

**Response:**
```json
{
  "is_correct": true,
  "correct_answer": "B",
  "updated_ability_theta": 0.6098,
  "questions_answered": 1,
  "is_completed": false,
  "study_plan": null
}
```

> When `is_completed` is `true`, the `study_plan` field contains the full AI-generated 3-step plan.

---

#### `GET /session/{session_id}`
Returns the full session state — useful for inspecting results and debugging.

---

## Adaptive Algorithm — How It Works

### The Model: 1-Parameter Logistic (1PL) IRT

Rather than simple +/- difficulty jumps, the engine uses **Item Response Theory (IRT)** — the same mathematical framework used in real standardised tests like the GRE and GMAT.

The probability of a correct answer is:

```
P(correct | θ, b) = 1 / (1 + e^(-1.702 × (θ - b)))
```

Where:
- **θ (theta)** = student's estimated ability (starts at 0.5)
- **b** = question difficulty (0.1 to 1.0)
- **1.702** = standard IRT scaling constant

### Ability Update After Each Answer

```
If correct:   θ_new = θ + 0.15 × (1 - P)
If incorrect: θ_new = θ - 0.15 × P
```

This means:
- Getting an **easy question right** barely moves the score (expected — low information)
- Getting a **hard question right** moves the score up significantly (surprising — high information)
- Theta is always kept between **0.05 and 0.95**

### Next Question Selection

The engine picks the unanswered question from MongoDB whose difficulty is **closest to the student's current theta** — the point of maximum information under the 1PL model.

---

## AI Log — How AI Tools Were Used

This project was built using **Claude (Anthropic)** as a development co-pilot throughout. Here is an honest breakdown:

### What AI did well ✅

- **Full project scaffold** — models, database, algorithm, API, and frontend generated as a complete consistent codebase
- **IRT math implementation** — 1PL logistic formula and online EAP gradient update translated correctly into Python with proper numerical clipping
- **20 GRE seed questions** — diverse questions across 5 topics with calibrated difficulty scores
- **Student frontend** — complete `index.html` with all 3 states, feedback animations, and study plan rendering
- **AI study plan prompt** — structured performance summary designed to produce specific, actionable 3-step responses from Claude

### What required manual work 🔧

- **Motor async patterns** — AI occasionally mixed sync PyMongo with async Motor; required manual testing against a live MongoDB instance to fix
- **CORS configuration** — `allow_origins` needed manual tuning so the local `index.html` file could call the FastAPI backend without being blocked
- **Windows environment setup** — terminal commands and file creation steps had to be adapted manually from Unix-style AI suggestions

---

## Questions Included (20 Total)

| Topic | Count | Difficulty Range |
|-------|-------|-----------------|
| Algebra | 5 | 0.1 – 0.55 |
| Geometry | 5 | 0.1 – 0.70 |
| Vocabulary | 5 | 0.2 – 0.85 |
| Data Analysis | 4 | 0.2 – 0.65 |
| Critical Reasoning | 2 | 0.70 – 0.90 |

---

## Evaluation Checklist

| Criterion | Implementation |
|-----------|---------------|
| **System Design** | Separate MongoDB collections; correct answers never sent to client; answered questions excluded via `$nin` |
| **Algorithmic Logic** | Mathematically grounded 1PL IRT — not a simple difficulty bump |
| **AI Proficiency** | Per-topic accuracy → structured prompt → 3-step plan via Claude API |
| **Code Hygiene** | Full type hints, Pydantic v2, async throughout, error handling on all external calls |
| **Frontend** | Clean student UI — no technical jargon, no JSON exposed to the user |
