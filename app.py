from flask import Flask

app= Flask(__name__)

@app.route('/')  #basically we created a URL 
def home():
    return "App is running"

if __name__ == '__main__': 
    app.run(debug=True)