import json
import os
import re
import PyPDF2
import docx
from flask import Flask, redirect, render_template, request, session, url_for

from ai import analyze_resume
from db import Base, SessionLocal, engine
import models

# Step 1: Create the Flask application and configure a secret key for encrypted user sessions
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "secret123")

# Step 2: Ensure all database tables (users, reports) exist in TiDB before handling requests
Base.metadata.create_all(bind=engine)


# Helper: Clean up PDF extraction artifacts (extra spaces/newlines) for neat preview display
def _clean_resume_preview(text):
    if not text:
        return ""
    # Collapse tabs/newlines/repeated spaces into single spaces
    cleaned = re.sub(r"\s+", " ", text).strip()
    # Fix spaces accidentally inserted around punctuation, emails, and URLs by PDF readers
    cleaned = re.sub(r"\s+([.,;!?@])", r"\1", cleaned)
    cleaned = re.sub(r"@\s+", "@", cleaned)
    cleaned = re.sub(r"\.\s+(com|org|net|edu|in|io|dev|ai)\b", r".\1", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*/\s*", "/", cleaned)
    return cleaned


# Helper: Extract plain text from an uploaded .pdf or .docx resume file
def _extract_resume_text(file):
    filename = (file.filename or "").lower()

    if filename.endswith(".pdf"):
        try:
            # Read each page of the PDF and concatenate its extracted text
            pdf_reader = PyPDF2.PdfReader(file)
            text = "".join(page.extract_text() or "" for page in pdf_reader.pages)
            return text.strip(), None
        except Exception as e:
            return None, f"PDF error: {str(e)}"

    if filename.endswith(".docx"):
        try:
            # Read each paragraph from the Word document and join with newlines
            doc = docx.Document(file)
            text = "\n".join(para.text for para in doc.paragraphs)
            return text.strip(), None
        except Exception as e:
            return None, f"Docx error: {str(e)}"

    return None, "Unsupported file format. Please upload a .pdf or .docx file."


# Route 1: Home — redirect logged-in users to dashboard, otherwise to login
@app.route('/')
def home():
    if "user" in session:
        return redirect("/dashboard")
    return redirect("/login")


# Route 2: Login — authenticate existing user against TiDB and store email in session
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        # Query the users table for a matching email and password
        with SessionLocal() as db:
            user = db.query(models.User).filter_by(email=email, password=password).first()

        if user:
            # Save the user's email in the Flask session cookie so later routes know who is logged in
            session["user"] = user.email
            return redirect("/dashboard")

        # Re-render login page with a friendly error message on wrong credentials
        return render_template('login.html', error="Invalid email or password.")

    return render_template('login.html')


# Route 3: Signup — register a new user account in TiDB if the email is not already taken
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        if not email or not password:
            return render_template("signup.html", error="Email and password are required.")

        with SessionLocal() as db:
            # Check if an account with this email already exists
            existing_user = db.query(models.User).filter_by(email=email).first()
            if existing_user:
                return render_template("signup.html", error="User already exists.")

            # Create and save the new User row in TiDB
            user = models.User(email=email, password=password)
            db.add(user)
            db.commit()

        return redirect("/login")

    return render_template("signup.html")


# Route 4: Dashboard — upload/paste resume, analyze against target role via OpenAI, and save report
@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    # Protect this page so only logged-in users can access it
    if "user" not in session:
        return redirect("/login")

    result = None

    if request.method == "POST":
        user_goal = (request.form.get("role") or "").strip()
        resume_text = (request.form.get("resume") or "").strip()
        file = request.files.get("file")

        # Step A: If the user uploaded a file, extract its text (overrides empty textarea)
        if file and file.filename:
            extracted_text, file_error = _extract_resume_text(file)
            if file_error:
                result = {"error": file_error}
            else:
                resume_text = extracted_text

        # Step B: Validate that we have both resume text and a target role, then run AI analysis
        if result is None:
            if not resume_text or not user_goal:
                result = {"error": "Please provide your resume and target role."}
            else:
                try:
                    # Call OpenAI via ai.py to get skills, missing_skills, roadmap, and interview_questions
                    result = analyze_resume(resume_text, user_goal)

                    # Step C: Save successful analysis results to the reports table in TiDB
                    if result and not result.get("error"):
                        with SessionLocal() as db:
                            user = db.query(models.User).filter_by(email=session["user"]).first()
                            if user:
                                report = models.Reports(
                                    user_id=user.id,
                                    resume_text=resume_text,
                                    result=json.dumps(result)
                                )
                                db.add(report)
                                db.commit()
                except Exception as e:
                    result = {"error": f"AI error: {str(e)}"}

    return render_template(
        "dashboard.html",
        user=session["user"],
        result=result
    )


# Route 5: History — fetch all previously saved resume analyses for the logged-in user
@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/login")

    parsed_reports = []
    with SessionLocal() as db:
        user = db.query(models.User).filter_by(email=session["user"]).first()
        if user:
            # Load all reports belonging to this user, newest first
            reports = (
                db.query(models.Reports)
                .filter_by(user_id=user.id)
                .order_by(models.Reports.id.desc())
                .all()
            )
            # Convert each stored JSON string back into a Python dictionary for Jinja rendering
            for r in reports:
                try:
                    parsed_result = json.loads(r.result) if r.result else {}
                except Exception:
                    parsed_result = {}

                parsed_reports.append({
                    "resume": _clean_resume_preview(r.resume_text),
                    "result": parsed_result
                })

    return render_template("history.html", reports=parsed_reports)


# Route 6: Logout — clear the user session and redirect back to login
@app.route('/logout')
def logout():
    session.pop("user", None)
    return redirect(url_for('login'))


# Run the Flask development server
if __name__ == '__main__':
    app.run(debug=True)