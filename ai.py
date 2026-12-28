from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
import json
import os

# Load environment variables from a local .env file (if present in the project root)
_ENV_PATH = Path(__file__).with_name(".env")
if _ENV_PATH.exists():
    load_dotenv(dotenv_path=_ENV_PATH)


def analyze_resume(resume_text, user_goal):
    """Analyze resume_text against user_goal using OpenAI and return structured JSON."""
    # Step 1: Read the OpenAI API key from the environment
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {
            "skills": [],
            "missing_skills": [],
            "roadmap": [],
            "interview_questions": [],
            "error": "OPENAI_API_KEY is not set. Add it to your environment or .env file.",
        }

    # Step 2: Initialize the OpenAI client with the API key
    client = OpenAI(api_key=api_key)

    # Step 3: Build the prompt instructing the model to return strict JSON
    prompt = f"""
    You are a senior software engineer and hiring manager.

    Evaluate the resume based on the user's goal.

    User goal: "{user_goal}"

    STRICT RULES:
    - Extract only relevant skills for this goal
    - Remove irrelevant tools[ excel for backend, etc]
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
        # Step 4: Send the prompt to OpenAI Chat Completions API
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            temperature=0.3,
            messages=[
                {"role": "system", "content": "You are a strict hiring manager."},
                {"role": "user", "content": prompt},
            ],
        )
        content = (response.choices[0].message.content or "").strip()

        # Step 5: Extract the JSON object from the model output and parse it into a dict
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
