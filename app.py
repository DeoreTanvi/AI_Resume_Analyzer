from flask import Flask, redirect, render_template, url_for, request, session
from db import init_db, Base, engine, SessionLocal
from ai import analyze_resume
import models
import PyPDF2
import docx
import json

app = Flask(__name__)
app.secret_key = "secret123"

Base.metadata.create_all(bind=engine)


# Home
@app.route('/')  # basically we created a URL
def home():
    if "user" in session:
        return redirect("/dashboard")
    return redirect("/login")


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        with SessionLocal() as db:
            user = db.query(models.User).filter_by(email=email, password=password).first()

        if user:
            session["user"] = user.email
            return redirect("/dashboard")
        return "Invalid credentials"

    return render_template('login.html')


# Signup
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        if not email or not password:
            return "Email and password are required"

        with SessionLocal() as db:
            existing_user = db.query(models.User).filter_by(email=email).first()
            if existing_user:
                return "User already exists"

            user = models.User(email=email, password=password)
            db.add(user)
            db.commit()

        return redirect("/login")

    return render_template("signup.html")


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if "user" not in session:
        return redirect("/login")

    result = None

    if request.method == "POST":
        user_goal = (request.form.get("role") or "").strip()
        resume_text = (request.form.get("resume") or "").strip()
        file = request.files.get("file")

        # File handling
        if file and file.filename:
            filename = file.filename.lower()
            if filename.endswith(".pdf"):
                try:
                    pdf_reader = PyPDF2.PdfReader(file)
                    text = ""
                    for page in pdf_reader.pages:
                        text += page.extract_text() or ""
                    resume_text = text.strip()
                except Exception as e:
                    result = {"error": f"PDF error: {str(e)}"}

            elif filename.endswith(".docx"):
                try:
                    doc = docx.Document(file)
                    text = ""
                    for para in doc.paragraphs:
                        text += para.text + "\n"
                    resume_text = text.strip()
                except Exception as e:
                    result = {"error": f"Docx error: {str(e)}"}

            else:
                result = {"error": "Unsupported file format. Please upload a .pdf or .docx file."}

        if result is None:
            if not resume_text or not user_goal:
                result = {"error": "Please provide your resume and target role."}
            else:
                try:
                    result = analyze_resume(resume_text, user_goal)

                    # Save to db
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


# History
@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/login")

    parsed_reports = []
    with SessionLocal() as db:
        user = db.query(models.User).filter_by(email=session["user"]).first()
        if user:
            reports = (
                db.query(models.Reports)
                .filter_by(user_id=user.id)
                .order_by(models.Reports.id.desc())
                .all()
            )
            for r in reports:
                try:
                    parsed_result = json.loads(r.result) if r.result else {}
                except Exception:
                    parsed_result = {}

                parsed_reports.append({
                    "resume": r.resume_text or "",
                    "result": parsed_result
                })

    return render_template("history.html", reports=parsed_reports)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


if __name__ == '__main__':
    app.run(debug=True)