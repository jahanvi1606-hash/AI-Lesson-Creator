# AI-Lesson-Creator

## About the Project

AI-Lesson-Creator is an AI-based web application designed to help educators create structured lessons based on a topic, learning objective and preferred duration.

The application collects relevant research sources, generates lesson content using Google Gemini, and allows users to review and edit the generated material. It also includes two independent quality control checks for factual accuracy and instructional quality.

Users can save their lessons, reopen them later and download the final lesson along with its quality control reports in PDF format.

## Features

- Automated research from websites, books and YouTube videos.
- AI-powered lesson generation based on learning objectives.
- Predefined lesson durations of 15, 30, 45, 60, 90 and 120 minutes.
- Custom lesson duration between 5 and 300 minutes.
- Editable lesson content with formatted preview.
- Independent factual accuracy and instructional quality checks.
- Suggestions for improving lesson content.
- Save and reopen previously generated lessons.
- PDF export for final lessons and QC reports.
- Two interface themes: Lavender Bloom and Terra & Sage.

## Technology Stack

| Component | Technology |
| --- | --- |
| Frontend | React, JavaScript, CSS, Vite |
| Backend | Python, FastAPI, Uvicorn |
| AI | Google Gemini API |
| Database | SQLite |
| Research | DDGS, Requests, Beautiful Soup, Open Library, YouTube |
| Content Rendering | React Markdown, Remark GFM |
| PDF Generation | ReportLab |
| Version Control | Git and GitHub |

## Application Workflow

1. Enter the lesson title and learning objective.
2. Select a predefined or custom lesson duration.
3. Retrieve relevant research sources.
4. Generate the lesson using Gemini AI.
5. Review and edit the generated content.
6. Run both quality control checks.
7. Review feedback and make necessary changes.
8. Rerun the quality checks after editing.
9. Save and preview the final lesson.
10. Download the lesson and QC reports as PDFs.

## Quality Control System

The application uses two independent quality control layers to evaluate the generated lesson.

### QC1 - Research and Factual Accuracy

- Factual correctness
- Source reliability and relevance
- Citation and claim support
- Internal consistency
- Research gaps and limitations

### QC2 - Instructional Quality

- Learning-objective alignment
- Clarity and instructional structure
- Examples and practical activities
- Learner engagement and assessment
- Selected lesson duration feasibility
- Accessibility and explanation quality

Both reports include an overall assessment, strengths, identified issues, supporting evidence, suggestions and limitations.

Users can make changes based on the feedback and run the quality checks again.

## Project Structure

```text
AI-Lesson-Creator/
├── backend/
│   ├── main.py
│   ├── research.py
│   ├── lesson_generator.py
│   ├── qc.py
│   ├── storage.py
│   ├── export.py
│   ├── requirements.txt
│   ├── .env.example
│   └── .gitignore
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.10 or above
- Node.js 22.12+ or 20.19+
- npm
- Git
- Google Gemini API key
- Internet connection

### 1. Clone the Repository

```bash
git clone https://github.com/jahanvi1606-hash/AI-Lesson-Creator.git
cd AI-Lesson-Creator
```

### 2. Backend Setup

Open a terminal from the project directory and run the following commands:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create the environment file:

```powershell
Copy-Item .env.example .env
```

Open the `.env` file inside the backend folder and add your Gemini API key:

```env
GEMINI_API_KEY=your_api_key_here
```

Start the backend server:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

Backend URL: http://localhost:8000

API Documentation: http://localhost:8000/docs

### 3. Frontend Setup

Open a separate terminal from the project directory:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173 in your browser.

Keep both the frontend and backend servers running while using the application.

## Example Use Cases

- Creating structured classroom lessons.
- Preparing programming tutorials.
- Designing technical training sessions and workshops.
- Creating teaching material for different lesson durations.
- Reviewing educational content for factual accuracy and instructional quality.

## Data Storage and Security

Lessons, research references and quality control reports are stored locally using SQLite.

The database is created automatically when required. API keys are stored in a separate environment file and excluded from version control.

Users must provide their own Gemini API key to run the application.

## Current Limitations

- Research results depend on external websites and search services.
- Some websites may restrict content extraction.
- Book and video references generally contain metadata rather than complete content.
- AI-generated lessons and QC reports require human review.
- Gemini API requests depend on model availability and usage limits.
- PDF exports use the saved version of the lesson.
- The application currently runs locally and does not include user authentication.

## Future Improvements

- Improved research retrieval and source verification.
- User authentication and personalized dashboards.
- Cloud deployment and online lesson storage.
- Multilingual lesson generation.
- Improved mobile responsiveness.
- Additional document export formats.

## Author

**Jahanvi Srivastava**

GitHub: [jahanvi1606-hash](https://github.com/jahanvi1606-hash)