import json
import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

_ENV_PATH = Path(__file__).with_name(".env")
if _ENV_PATH.exists():
    load_dotenv(dotenv_path=_ENV_PATH)


def analyze_resume(resume_text: str, user_goal: str) -> dict:
    """Analyze resume text against a target role and return structured career feedback."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {"error": "OPENAI_API_KEY is not set. Add it to your environment or .env file."}

    client = OpenAI(api_key=api_key)
    prompt = f"""
Analyze the following resume for the target role: "{user_goal}".
Return ONLY a valid JSON object with these exact keys:
- "skills": list of strings (relevant skills found in the resume)
- "missing_skills": list of strings (key skills needed for the target role that are missing)
- "Roadmap": list of strings (step-by-step learning/action plan to reach the target role)
- "interview_questions": list of strings (likely interview questions for this role and resume)

Resume:
{resume_text}
""".strip()

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an expert career coach and technical recruiter. Respond with valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        content = response.choices[0].message.content or "{}"
        data = json.loads(content)
        return {
            "skills": data.get("skills", []),
            "missing_skills": data.get("missing_skills", []),
            "Roadmap": data.get("Roadmap", []),
            "interview_questions": data.get("interview_questions", []),
        }
    except Exception as exc:
        return {"error": str(exc)}
