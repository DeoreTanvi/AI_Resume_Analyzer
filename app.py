from flask import Flask, redirect, render_template, url_for, request, session
from db import init_db, Base, engine, SessionLocal
import models
import PyPDF2
import docx
import json
app = Flask(__name__)
init_db()


@app.route('/')  #basically we created a URL 
def home():
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    return render_template('signup.html')


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    return render_template('dashboard.html', user='User')


@app.route('/history')
def history():
    return render_template('history.html')


@app.route('/logout')
def logout():
    return redirect(url_for('login'))


if __name__ == '__main__': 
    app.run(debug=True)