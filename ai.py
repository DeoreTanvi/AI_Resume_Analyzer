from pathlib import Path
from dotenv import load_dotenv
import json
import os
import time
import requests

# Load environment variables from a local .env file (if present in the project root)
_ENV_PATH = Path(__file__).with_name(".env")
if _ENV_PATH.exists():
    load_dotenv(dotenv_path=_ENV_PATH)

# Primary model and fallback models to use if one returns 503 (temporary high demand)
GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite",
]
_TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}


def _call_gemini_model(model_name, api_key, prompt):
    """Send one generateContent request to a specific Gemini model with short retries on 503."""
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "responseMimeType": "application/json",
        },
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    last_error = None
    # Retry up to 2 times per model when Google's servers are temporarily busy (503/429/timeout)
    for attempt in range(2):
        try:
            response = requests.post(endpoint, headers=headers, json=payload, timeout=30)
            if response.ok:
                return response.json(), None

            last_error = f"Gemini API error ({response.status_code}): {response.text}"
            # Only retry on temporary server/rate-limit errors; fail fast on auth/bad-request errors
            if response.status_code not in _TRANSIENT_STATUS_CODES:
                return None, (last_error, False)
        except requests.Timeout:
            last_error = f"Gemini request timed out on {model_name}."

        if attempt == 0:
            time.sleep(1.5)

    return None, (last_error, True)


def analyze_resume(resume_text, user_goal):
    """Analyze resume_text against user_goal using Google Gemini and return structured JSON."""
    # Reload .env on each call so updating GEMINI_API_KEY works without restarting Flask
    if _ENV_PATH.exists():
        load_dotenv(dotenv_path=_ENV_PATH, override=True)

    # Step 1: Read the Gemini API key from the environment
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        return {
            "skills": [],
            "missing_skills": [],
            "roadmap": [],
            "interview_questions": [],
            "error": "GEMINI_API_KEY is not set. Paste your key in the .env file.",
        }

    # Step 2: Build the prompt instructing Gemini to return strict JSON
    prompt = f"""
    You are a senior software engineer and strict hiring manager.

    Evaluate the resume based on the user's goal.

    User goal: "{user_goal}"

    STRICT RULES:
    - Extract only relevant skills for this goal
    - Remove irrelevant tools [excel for backend, etc.]
    - Identify real gaps
    - Generate roadmap only for missing skills
    - Make output DIFFERENT based on goal

    Return only JSON:
    {{
        "skills": [],
        "missing_skills": [],
        "roadmap": [],
        "interview_questions": []
    }}
    Resume:
    {resume_text}
    """

    try:
        # Step 3: Try the primary model, and automatically fall back if it hits 503 high demand
        data = None
        last_error = "Gemini API request failed."
        for model_name in GEMINI_MODELS:
            data, err_info = _call_gemini_model(model_name, api_key, prompt)
            if data is not None:
                break
            last_error, should_fallback = err_info
            if not should_fallback:
                raise ValueError(last_error)

        if data is None:
            raise ValueError(last_error)

        # Step 4: Extract the generated JSON text from the first candidate response
        candidates = data.get("candidates") or []
        if not candidates:
            raise ValueError("Gemini returned no candidates.")

        parts = candidates[0].get("content", {}).get("parts") or []
        content = "".join(part.get("text", "") for part in parts).strip()

        # Step 5: Parse the JSON object into a Python dictionary for dashboard/history rendering
        start = content.find("{")
        end = content.rfind("}") + 1
        if start == -1 or end <= start:
            raise ValueError("Model response did not contain valid JSON.")

        return json.loads(content[start:end])

    except Exception as e:
        # Return an empty structure with the error message so the UI never crashes
        return {
            "skills": [],
            "missing_skills": [],
            "roadmap": [],
            "interview_questions": [],
            "error": str(e),
        }
