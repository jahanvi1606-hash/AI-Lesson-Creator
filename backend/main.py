
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google import genai

load_dotenv()

app = FastAPI(
    title="AI-Lesson-Creator",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "AI-Lesson-Creator Backend",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/test-ai")
def test_ai():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key is not configured."
        )

    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents="Reply with exactly: Gemini connection successful"
        )

        return {
            "status": "success",
            "response": response.text
        }

      
    except Exception as e:
        print("GEMINI ERROR:", type(e).__name__, str(e), flush=True)
        raise HTTPException(
            status_code=502,
            detail="Gemini connection failed. Check the API key, model availability, and quota."
        )


@app.get("/research")
def get_research(title: str = "", objective: str = ""):
    from research import research_lesson

    if not title.strip() or not objective.strip():
        raise HTTPException(
            status_code=400,
            detail="Lesson title and learning objective are required."
        )

    try:
        results = research_lesson(title, objective)
        return results

    except Exception as e:
        print(
            "RESEARCH ERROR:",
            type(e).__name__,
            str(e),
            flush=True
        )
        raise HTTPException(
            status_code=502,
            detail="Research failed. Please retry."
        ) from e


@app.post("/lessons")
def save_lesson_endpoint(lesson: dict):
    from storage import save_lesson

    try:
        return save_lesson(lesson)
    except (ValueError, TypeError) as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        ) from e


@app.get("/lessons")
def list_lessons_endpoint():
    from storage import list_lessons
    return list_lessons()


@app.get("/lessons/{lesson_id}")
def get_lesson_endpoint(lesson_id: str):
    from storage import get_lesson

    lesson = get_lesson(lesson_id)

    if lesson is None:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found."
        )

    return lesson


@app.get("/lessons/{lesson_id}/export/{document_type}")
def export_lesson_pdf(lesson_id: str, document_type: str):
    from fastapi.responses import Response
    from storage import get_lesson
    from export import create_pdf

    lesson = get_lesson(lesson_id)

    if lesson is None:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found."
        )

    filenames = {
        "lesson": "Final_Lesson.pdf",
        "qc1": "QC_Report_1_Factual_Accuracy.pdf",
        "qc2": "QC_Report_2_Instructional_Quality.pdf"
    }

    if document_type not in filenames:
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF export type."
        )

    try:
        pdf_content = create_pdf(
            lesson,
            document_type
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        ) from e

    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filenames[document_type]}"'
        }
    )


@app.post("/generate-lesson")
def generate_lesson_endpoint(payload: dict):
    from lesson_generator import generate_lesson

    title = str(payload.get("title") or "").strip()
    objective = str(
        payload.get("learning_objective") or ""
    ).strip()
    research = payload.get("research")
    duration = payload.get("duration", 45)

    if type(duration) is not int or not 5 <= duration <= 300:
        raise HTTPException(
            status_code=400,
            detail="Lesson duration must be between 5 and 300 minutes."
        )

    if not title or not objective:
        raise HTTPException(
            status_code=400,
            detail="Lesson title and learning objective are required."
        )

    if not isinstance(research, dict) or not any(
        research.get(key)
        for key in ("websites", "books", "videos")
    ):
        raise HTTPException(
            status_code=400,
            detail="Research sources are required before lesson generation."
        )

    try:
        content = generate_lesson(
            title,
            objective,
            research,
            duration
        )

        return {
            "title": title,
            "learning_objective": objective,
            "content": content,
            "duration_minutes": duration
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        ) from e

    except RuntimeError as e:
        message = str(e)

        status = (
            503
            if "temporarily overloaded" in message
            else 502
        )

        raise HTTPException(
            status_code=status,
            detail=message
        ) from e


@app.post("/qc1")
def qc1_endpoint(payload: dict):
    from qc import run_qc1

    title = str(payload.get("title") or "").strip()
    objective = str(payload.get("learning_objective") or "").strip()
    content = str(payload.get("content") or "").strip()
    duration = payload.get("duration", 45)

    if type(duration) is not int or not 5 <= duration <= 300:
        raise HTTPException(
            status_code=400,
            detail="Lesson duration must be between 5 and 300 minutes."
        )
    research = payload.get("research") or {}

    if not title or not objective or not content:
        raise HTTPException(
            status_code=400,
            detail="Title, objective and lesson content are required."
        )

    if not isinstance(research, dict):
        raise HTTPException(
            status_code=400,
            detail="Research must be an object."
        )

    try:
        return run_qc1(title, objective, content, research)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except RuntimeError as exc:
        status = 503 if "overloaded" in str(exc).lower() else 502
        raise HTTPException(
            status_code=status,
            detail=str(exc)
        ) from exc


@app.post("/qc2")
def qc2_endpoint(payload: dict):
    from qc import run_qc2

    title = str(payload.get("title") or "").strip()
    objective = str(payload.get("learning_objective") or "").strip()
    content = str(payload.get("content") or "").strip()
    duration = payload.get("duration", 45)

    if type(duration) is not int or not 5 <= duration <= 300:
        raise HTTPException(
            status_code=400,
            detail="Lesson duration must be between 5 and 300 minutes."
        )

    if not title or not objective or not content:
        raise HTTPException(
            status_code=400,
            detail="Title, objective and lesson content are required."
        )

    try:
            return run_qc2(title, objective, content, duration=duration)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except RuntimeError as exc:
        status = 503 if "overloaded" in str(exc).lower() else 502
        raise HTTPException(
            status_code=status,
            detail=str(exc)
        ) from exc
