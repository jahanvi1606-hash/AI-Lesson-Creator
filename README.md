# AI-Lesson-Creator

An end-to-end local web application that helps instructors research a topic, generate a **45-minute lesson**, independently check factual accuracy and instructional quality, make edits, save lessons, and export a final lesson and its two QC reports as PDFs.

This is a **local demonstration application** built with React/Vite, FastAPI, SQLite and Google's Gemini API. No public deployment or paid domain is required to run it. The user supplies their own Gemini API key.

## Features

1. **Topic and objective:** Enter a lesson title and a measurable learning objective.
2. **Research:** Search for relevant web articles, book listings and YouTube videos. Extract limited article text where accessible; book and video results are metadata, not full texts or transcripts.
3. **AI lesson creation:** Generate teaching content for a 45-minute session, with exercises, knowledge checks and references.
4. **Instructor editing:** Switch between readable Markdown preview and an editable text view. Instructors can copy QC suggestions and make their own revisions.
5. **Two independent QC layers:**
   - **QC1 — Research and Factual Accuracy:** factual correctness, source reliability, citation support, internal consistency and research gaps.
   - **QC2 — Instructional Quality:** objective alignment, teaching structure, practical examples, learner engagement, lesson duration and accessibility.
   - Each QC report includes criterion-level assessment (**Pass**, **Needs Attention** or **Not Verified**), strengths, identified issues, evidence, suggestions and limitations.
6. **Save and reopen:** Store lessons, research and the latest QC reports in a local SQLite database.
7. **Final preview and PDFs:** Review the lesson in-browser, then export the **saved** lesson with references or either QC report to PDF.
8. **Two visual themes:** Lavender Bloom and Terra & Sage.

## Technology

| Layer | Technology |
| --- | --- |
| Frontend | React 19, Vite 8, `react-markdown`, `remark-gfm` |
| Backend | Python, FastAPI, Uvicorn |
| AI | Google Gen AI SDK / Gemini (`gemini-3.5-flash-lite` in the supplied source) |
| Research | `ddgs`, Requests, Beautiful Soup, Open Library and YouTube search |
| Persistence | SQLite (`backend/lessons.db`, created automatically) |
| Exports | ReportLab PDF generator |

## Prerequisites

- Windows 10/11 (instructions below use PowerShell); macOS and Linux should work with adjusted activation commands.
- Python **3.10+** and `pip`.
- Node.js **22.12+** with npm (or Node.js **20.19+**).
- An internet connection for research and AI calls.
- A valid Google Gemini API key with access to the model configured in `backend/lesson_generator.py` and `backend/qc.py`. Model availability depends on the provider and your account.

## Installation and startup (Windows PowerShell)

Open **two separate terminals** from the project root (the directory containing `backend` and `frontend`).

### Terminal 1 — Backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend/.env`, replace the placeholder with your own key, and save:

```dotenv
GEMINI_API_KEY=your_real_gemini_api_key_here
```

**Never commit or share `backend/.env` or your real API key.**

Start the server in that same terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

Useful checks:
- Backend health: <http://127.0.0.1:8000/health>
- Interactive API documentation: <http://127.0.0.1:8000/docs>
- Optional AI connection check: <http://127.0.0.1:8000/test-ai> (makes a real Gemini request)

### Terminal 2 — Frontend

```powershell
cd frontend
npm ci
npm run dev
```

Open the Vite URL shown in the terminal, normally <http://localhost:5173/>. Keep both terminals running while using the application.

## How to use

1. Enter a lesson **title** and **learning objective**.
2. Click **Research** to fetch web, book and video references. Review the collected sources and any retrieval errors.
3. Click **Generate AI Lesson** and review the generated lesson. You can also edit the lesson directly in **Edit Text** mode.
4. Click **Save Lesson**. The application saves the current content and research.
5. Run **QC 1 — Factual Accuracy** and **QC 2 — Instructional Quality** separately. Review criterion-level results in the downloaded QC PDFs; the website highlights summary findings and suggestions.
6. If needed, use **Copy suggestion for editing**, switch to **Edit Text**, revise the lesson, and rerun both QCs. QC results for an older draft should not be treated as current results.
7. Click **Save Lesson** again to preserve the updated QC reports.
8. Click **Preview Final Lesson** to inspect the current lesson.
9. Download **Lesson PDF**, **QC1 PDF** and **QC2 PDF** after saving. The PDF download uses the saved database version, so save edits before exporting.
10. Use **Saved Lessons** to reopen a lesson, including its earlier research and QC reports.

## Manual demonstration / two test topics

Two useful demonstration cases are:

| Topic | Example learning objective | What to check |
| --- | --- | --- |
| Introduction to SQL Joins | Explain INNER, LEFT, RIGHT and FULL OUTER JOIN; combine two tables with SQL. | Source retrieval, executable examples, 45-minute pacing, both QC layers and PDF exports. |
| HTTP Requests and Responses | Explain GET vs POST and distinguish 2xx, 4xx and 5xx status categories. | Source quality, factual accuracy, active-learning suggestions, save/reopen and reports. |

For **each** topic, run both QC layers and export both audit PDFs. The exact audit findings may vary between Gemini calls; an empty issue list is valid only when the audit truly finds no issues. Independently review the generated lesson rather than relying on AI QC alone.

## Project structure

```text
AI-Lesson-Creator/
├── README.md
├── .gitignore
├── backend/
│   ├── .env.example          # Add your own key in a separate .env file
│   ├── requirements.txt      # Python dependencies
│   ├── main.py               # FastAPI endpoints
│   ├── research.py           # Research sources
│   ├── lesson_generator.py   # Gemini lesson generation
│   ├── qc.py                 # Separate QC1 and QC2 prompts and rubrics
│   ├── storage.py            # Local SQLite persistence
│   └── export.py             # Lesson and QC PDF exports
└── frontend/
    ├── package.json
    ├── package-lock.json
    ├── public/
    └── src/                  # React user interface
```

## Important limitations and troubleshooting

- **Gemini API is required:** Without a configured key and access to the model, lesson generation and both QC layers cannot run. The system does not generate fake success results if the AI request fails.
- **Research is network-dependent:** Some sites block extraction; search providers or YouTube result pages can change or rate-limit requests. Book and video entries generally contain metadata only.
- **AI output needs instructor review:** Factual and pedagogical checks can miss issues or report false positives. Check source citations and correct important problems before presenting lessons.
- **Local database:** `backend/lessons.db` is created as needed and deliberately excluded from the submission ZIP. An initial clean installation starts with no saved lessons.
- **Startup problems:** Ensure the backend and frontend terminals are both running. If port 8000 or 5173 is busy, close the existing server or configure matching ports/CORS/API URL values before starting.
- **PDF exports:** Exported lessons use the **saved** content; unsaved edits must be saved first. Lesson PDFs include the collected research references. QC PDFs include the evaluation criteria and recommendations.
- **Development scope:** This project is designed for a local instructor demo; it is not a production-grade multi-user service and does not include login or an authentication system.

## Submission

Submit either this cleaned ZIP **or** a public GitHub repository containing the same source files, plus the requested narrated screen recording. **Do not upload API keys, `.env`, virtual environments, `node_modules`, or the local SQLite database.**
