from flask import Flask, redirect, render_template, url_for, request, session
from db import init_db, Base, engine, SessionLocal
import models
import PyPDF2
import docx
import json
app = Flask(__name__)
app.secrete_key="secrete123"

Base.metadata.create_all(bind=engine)


#Home

@app.route('/')  #basically we created a URL 
def home():
    if "user" in session:
        return redirect("/dashboard")
    return redirect("/login")

@app.route('/login', methods=['GET', 'POST'])
def login():
    db=SessionLocal()
    if request.method=="POST":
        email=request.form.get("email")
        password=request.form.get("password")

        user=db.query(models.User).filter_by(email=email, password=password).first()

        if user:
            session["user"]=user.email
            return redirect("/dashboard")
        else:
            return "Invalid credentials"  
    return render_template('login.html')

#signup
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    db=SessionLocal()
    if request.method=="POST":
        email=request.form.get("email")
        password=request.form.get("password")

        existing_user=db.query(models.User).filter_by(email=email).first
        if existing_user:
            return "User already exists"

            user=models.User(email=email, password=password)
            db.add(user)
            db.commit()

            return redirect("/login")
        return render_template("signup.html")


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if "user" not in session:
        return redirect ("/login") 
    result=None

    if request.method=="POST":
        user_goal=request.form.get("role")
        resume_text=request.form.get("resume")

        file=request.files.get("file")

        #file handling 
        if file and file.name!="":
            if file.filename.endswith(".pdf"):
                try:
                    pdf_reader=PyPDF2.pdf_reader.pages:
                    text=""
                    for page in pdf_reader.pages:
                        text += page.extract_text() or ""
                    resume_text=text
                except Exception as e:
                    result ={"error": f"PDF error: {str(e)}"}

            elif file.filename.endswith(".docx"):
                try:
                    doc=docx.Document(file)
                    text=""
                    for para in doc.paragraphs:
                        text += para.text +"\n"
                    resume_text= text
                except Exception as e:
                    result= {"error:" f"Docx error:{str(e)}"}
                
        if resume_text and use_goal:
            try:
                result = analyze_resume(resume_text, user_goal) 
                

    return render_template('dashboard.html', user='User')


@app.route('/history')
def history():
    return render_template('history.html')


@app.route('/logout')
def logout():
    return redirect(url_for('login'))


if __name__ == '__main__': 
    app.run(debug=True)