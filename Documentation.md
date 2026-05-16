# Dynamic Question Generator (DQG) – Project Documentation

## 1) Overview
Dynamic Question Generator (DQG) is a Flask-based web application for creating, assigning, taking, and analyzing multiple-choice assessments with AI-powered features. Teachers can upload questions from CSV/PDF, organize them by folders, build tests with dynamic pools, and monitor student progress live. Students receive per-student randomized questions, AI study assistance, and AI-generated revision flashcards based on missed questions.

## 2) Key Features
- **Question management**
  - Upload CSV/PDF; extracted questions saved to database
  - Auto-organization via folder (topic) names and optional subfolders (e.g., “Data Structures/1”)
- **Test creation & assignment**
  - Create tests filtered by topic/folder, Bloom’s level, difficulty
  - Per-student randomized selection (e.g., 10 out of 25) so no two students get the same set
  - Assign to selected students with optional per-student question count
- **Student testing experience**
  - Horizontal question carousel with Next/Prev
  - One-minute per-question timer with auto-advance
  - Clean options layout (A/B/C/D with spacing)
- **Analytics & monitoring**
  - Teacher dashboards with charts & KPIs
  - Live Monitor page (Not Started / In Progress / Completed) + leaderboard
  - Results page with bar and doughnut charts, badges, and KPIs
- **AI-enhanced tools**
  - Dynamic Question Generator (Gemini 1.5 Flash): Generates new MCQs from folder samples
  - AI Assistant (student): Performance insights by topic/BL/difficulty and recommendations
  - AI Chat (student): Q&A chatbot to explain concepts or wrong answers
  - AI Revision: Generates flashcards (summaries) from missed questions
- **UI/UX**
  - Glassmorphism across pages, gradient backgrounds
  - Sticky/fixed navbar
  - Smooth light/dark toggle (app-wide)
  - Toasts auto-dismiss in 5 seconds

## 3) Tech Stack
- Backend: Python 3, Flask, Flask-SQLAlchemy
- DB: SQLite (via SQLAlchemy)
- Frontend: Jinja2 templates, Bootstrap 5, Chart.js
- AI & NLP (optional/fallbacks)
  - Google Gemini (generative): `google-generativeai`
  - Transformers summarization (BART): `transformers` (optional)
  - Sentence Transformers: `sentence-transformers` for semantic similarity
  - Advanced NLP: `spacy` (primary) or `nltk` (fallback) for tokenization, lemmatization, NER
  - TF-IDF: `scikit-learn` for keyword extraction

## 4) Data Model (database.py)
- User(id, username, email, password, role, created_at)
- Question(id, question_text, option_a..d, correct_answer, bl_level, topic, difficulty, creator_id, created_at)
- Test(id, title, description, teacher_id, num_questions, created_at)
- TestQuestion(id, test_id, question_id, question_number)
- Assignment(id, test_id, student_id, due_date, is_completed, completed_at)
- Answer(id, assignment_id, question_id, student_answer, is_correct, answered_at)
- Result(id, assignment_id, student_id, test_id, score, total_questions, percentage, time_taken, completed_at)

Notes:
- `Answer.question` relationship is defined for simpler template access.
- `Result.test` and `Result.assignment` relationships used for views.

## 5) Major Routes (app.py)
- **Landing + auth**
  - `GET /` (landing) and `GET /landing`
  - `GET/POST /login`, `GET/POST /register`, `GET /logout` → redirects to landing
- **Teacher**
  - Dashboard: `GET /teacher/dashboard`
  - Upload questions: `GET/POST /teacher/upload` (folder/subfolder organization)
  - Create test: `GET/POST /teacher/create_test` (dynamic dropdown from teacher’s folders)
  - Assign test: `GET/POST /teacher/assign/<test_id>` (per-student question count)
  - Assignments overview: `GET /teacher/assignments`
  - Monitor tests: `GET /teacher/monitor` + `GET /teacher/monitor_data?test_id=` (AJAX JSON)
  - Results: `GET /teacher/results?test_id=` (charts + table)
  - Students: `GET /teacher/students` (list + KPI)
  - AI Dynamic Generator: `GET/POST /teacher/dynamic_generator` (Gemini with NLP & semantic filtering)
  - Export Questions: `GET /teacher/dynamic_generator/export/<topic>` (CSV download)
  - Export Recent: `GET /teacher/dynamic_generator/export_recent` (CSV download, last 24h)
- **Student**
  - Dashboard: `GET /student/dashboard`
  - Assignments: `GET /student/assignments`
  - Take test: `GET/POST /student/test/<assignment_id>`
    - Randomized subset; per-question 60s timer; auto-advance on timeout
  - Result: `GET /student/result/<result_id>`
  - AI Assistant (insights): `GET /student/ai_assistant`
  - AI Chat: `GET /student/ai_chat`, `POST /ask_ai`
  - Revision flashcards: `GET /student/revision`

## 6) Question Upload & Folder Logic
- Teacher provides a “Folder/Category Name” during upload.
- If a folder exists already, the system auto-creates a numbered subfolder (e.g., “Topic/1”, “…/2”).
- The `topic` field of each `Question` stores the folder/subfolder string, which powers dynamic filters.

## 7) Test Creation & Randomization
- Teacher selects filters: topic/folder, BL level, difficulty; selects per-student number of questions.
- Test pool is built according to filters (may be larger than the per-student count).
- For each student/test attempt, a per-student deterministic shuffle (seeded by student_id and pool size) selects the subset.

## 8) Taking Tests – UX Details
- Navigation: horizontal carousel of question slides
- Timer: 60 seconds per question; resets on navigation; auto-advances when time expires
- Options: improved spacing (A/B/C/D pill + text gap)
- Progress: navigation sidebar with numbered tiles and a progress bar

## 9) Monitoring & Leaderboard
- `Monitor Tests` (teacher) shows:
  - Not Started: no answers saved
  - In Progress: some answers, no completion
  - Completed: result available
- Leaderboard aggregates student average % across the teacher’s tests
- JSON endpoint `/teacher/monitor_data` powers AJAX polling (every 10s)

## 10) Analytics & Results
- Teacher results page shows KPIs, a per-student bar chart, and a grade distribution doughnut chart, plus detailed table with badges.

## 11) AI Features
- **Dynamic Question Generator (teacher)**
  - Uses Gemini to produce `n` fresh MCQs from sample questions of a chosen folder
  - **Advanced NLP Processing**: Extracts concepts using tokenization, lemmatization, and Named Entity Recognition (NER)
  - **Semantic Similarity Filtering**: Uses Sentence Transformers to filter out duplicate or overly similar questions
  - **Concept Extraction**: Identifies key keywords, entities, and main concepts from sample questions to guide generation
  - **CSV Export**: Export generated questions or questions by topic to CSV format
  - Robust JSON extraction (supports fenced code blocks and plain arrays)
  - Saves generated questions to the same topic/folder
  - Configurable similarity threshold (0.5-0.95) for semantic filtering
- **AI Assistant (student)**
  - Computes accuracy by Topic, Bloom’s level, and Difficulty
  - KPIs: overall accuracy, attempts, topics mastered (≥80% with ≥3 attempts)
  - Recommends weak topics (lowest accuracy) for revision
- **AI Chat (student)**
  - `/student/ai_chat` page with chat UI; `POST /ask_ai` returns short conceptual answers
  - Uses Gemini when available; otherwise a graceful fallback reply
- **AI Revision (student)**
  - Gathers missed questions (incorrect answers), generates concise summaries for flashcards
  - Summarization pipeline preference: Transformers (BART) → Gemini → simple fallback

## 12) Frontend & UI
- **Styling:** `static/css/style.css`
  - Glassmorphism surfaces (cards, navbar, panels)
  - Fixed navbar; left sidebar for authenticated users
  - Hidden scrollbars while preserving scroll behavior
  - Landing page with hero section, feature cards, brand right-aligned controls
- **JS helpers:** `static/js/main.js`
  - Theme toggle persistence (app-wide)
  - Toast/alerts auto-dismiss after 5 seconds (base toasts and bootstrap alerts)

## 13) Configuration & Environment
- Requirements: `requirements.txt` (Flask, SQLAlchemy, pandas/openpyxl, google-generativeai, pdfplumber, sentence-transformers, spacy, scikit-learn, nltk)
- **NLP Setup**:
  - **spaCy**: After installing, download English model: `python -m spacy download en_core_web_sm`
  - **NLTK**: Data will be downloaded automatically on first use (punkt, wordnet, etc.)
- **Sentence Transformers**: Model (`all-MiniLM-L6-v2`) downloads automatically on first use
- Optional: `transformers` for summarization (if you plan to enable BART locally)
- Environment variable for Gemini: `GEMINI_API_KEY`
  - Windows (PowerShell): `$Env:GEMINI_API_KEY="YOUR_KEY"`
  - macOS/Linux: `export GEMINI_API_KEY=YOUR_KEY`

## 14) Running the App
1. Create and activate a virtual environment (recommended).
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Download spaCy English model (recommended):
   ```bash
   python -m spacy download en_core_web_sm
   ```
   If spaCy is not available, NLTK will be used as fallback (data downloads automatically).
4. (Optional) Set `GEMINI_API_KEY` if you want AI generation.
5. Run the app:
   ```bash
   python app.py
   ```
6. Open `http://127.0.0.1:5000/` in the browser.

## 15) Usage Flow
- **Teacher**
  1. Upload questions to a folder (e.g., “Data Structures”) → subfolders created automatically on repeated uploads
  2. Create a test, selecting folder/topic, BL level, difficulty; choose per-student number of questions
  3. Assign test to selected students; optionally adjust per-student question count
  4. Monitor progress live; view results with charts
  5. (Optional) Use the Dynamic Generator to expand the question bank in a folder:
     - Select a topic folder with existing questions
     - Configure generation parameters (difficulty, Bloom's level, engineering level)
     - Adjust semantic similarity threshold (0.5-0.95) to control filtering strictness
     - Generate questions - AI extracts concepts using NLP and filters duplicates
     - Export generated questions to CSV for backup or external use
- **Student**
  1. See assigned tests and start exam
  2. Answer questions (timer per question)
  3. After submission, see results
  4. Use AI Assistant to see weak areas; AI Chat to ask questions; Revision to study flashcards

## 16) Security & Roles
- Roles: `teacher` or `student` assigned at registration
- Session-based authentication; routes gated per role
- Basic CSRF-not-included (Flask-WTF not used); if required, add CSRF protection for forms
- Passwords hashed using Werkzeug

## 17) CSV Format
- CSV expected columns: Question, Option A, Option B, Option C, Option D, Answer, BL Level (and optionally difficulty/topic)
- The uploader sets the folder/topic. If none provided in CSV, the folder is used as topic.

## 18) Extensibility & Future Work
- Add bank-wide search and bulk edit for questions
- Add per-question time tracking in results (time_taken per question)
- Enhance Monitor with websockets for truly real-time updates
- Add exam analytics exports (CSV/PDF reports)
- Integrate vector search (FAISS/Sentence Transformers) for AI Chat context retrieval from course notes
- Add test versioning and draft publishing
- Add image/math support in questions (e.g., LaTeX rendering)

## 19) Troubleshooting
- **AI Dynamic Generator "Could not parse JSON…"**
  - Ensure the API key is set; check rate limits; content must include a valid JSON array
  - The code already tries fenced code blocks and bracketed arrays
- **"Access denied" when navigating**
  - Make sure you're logged in and your role matches the route
- **Upload issues**
  - Validate CSV format and file size (max ~16MB)
- **NLP/Semantic Filtering not working**
  - Ensure spaCy model is installed: `python -m spacy download en_core_web_sm`
  - If spaCy fails, NLTK will be used automatically (data downloads on first use)
  - Sentence Transformers model downloads automatically on first use (may take a few minutes)
  - Check console logs for specific error messages
- **Semantic filtering removes all questions**
  - Lower the similarity threshold (e.g., from 0.85 to 0.75) to allow more similar questions
  - Higher threshold = more strict filtering (fewer similar questions allowed)

---
Maintained by: DQG Team
