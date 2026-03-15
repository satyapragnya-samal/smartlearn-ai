import os
import json
import subprocess
import PyPDF2
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import google.generativeai as genai
from dotenv import load_dotenv

# INITIAL SETUP
load_dotenv()
app = Flask(__name__)
app.config['SECRET_KEY'] = 'smartlearn-ai-2026-pro-key'

# DATABASE & UPLOAD PATHS (Corrected for Render/Linux)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_DIR = os.path.join(BASE_DIR, 'database')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')

# Create necessary folders immediately
os.makedirs(DB_DIR, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Use 3 slashes for absolute path in SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(DB_DIR, 'users.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db = SQLAlchemy(app)

# AUTHENTICATION SETUP
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# AI CONFIGURATION
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
AI_MODEL_NAME = 'gemini-3.1-flash-lite-preview' 
ai_model = genai.GenerativeModel(AI_MODEL_NAME)

# --- DATABASE MODELS ---

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    xp = db.Column(db.Integer, default=100)
    roadmap = db.Column(db.Text, nullable=True)
    total_questions = db.Column(db.Integer, default=0)
    total_correct = db.Column(db.Integer, default=0)
    activities = db.relationship('Activity', backref='student', lazy=True)

class Activity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    xp_gained = db.Column(db.Integer, default=0)
    date = db.Column(db.Date, default=datetime.utcnow().date)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Initialize Database Tables
with app.app_context():
    db.create_all()

# --- AUTH & CORE ROUTES ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        # Check if email already exists to prevent crash
        existing_user = User.query.filter_by(email=request.form['email']).first()
        if existing_user:
            flash('Email already registered.', 'danger')
            return redirect(url_for('signup'))
            
        hashed_pw = generate_password_hash(request.form['password'], method='pbkdf2:sha256')
        new_user = User(username=request.form['username'], email=request.form['email'], password=hashed_pw)
        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            print(f"Signup Error: {e}")
            flash('Error creating account. Try a different username.', 'danger')
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email']).first()
        if user and check_password_hash(user.password, request.form['password']):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    graph_data = []
    graph_labels = []
    for i in range(6, -1, -1):
        target_date = datetime.utcnow().date() - timedelta(days=i)
        graph_labels.append(target_date.strftime('%a'))
        activity = Activity.query.filter_by(user_id=current_user.id, date=target_date).first()
        graph_data.append(activity.xp_gained if activity else 0)

    return render_template('dashboard.html', user=current_user, graph_data=graph_data, graph_labels=graph_labels)

@app.route('/profile')
@login_required
def profile():
    accuracy = 0
    if current_user.total_questions and current_user.total_questions > 0:
        accuracy = round((current_user.total_correct / current_user.total_questions) * 100, 1)
    
    rank = "Novice Scholar"
    if current_user.xp > 500: rank = "Bronze Expert"
    if current_user.xp > 1000: rank = "Silver Master"
    if current_user.xp > 2000: rank = "Gold Grandmaster"

    return render_template('profile.html', user=current_user, accuracy=accuracy, rank=rank)

@app.route('/pdf_assistant', methods=['GET', 'POST'])
@login_required
def pdf_assistant():
    if request.method == 'POST':
        if 'file' not in request.files:
            return jsonify({"error": "No file uploaded"}), 400
        
        file = request.files['file']
        action = request.form.get('action')
        
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        try:
            reader = PyPDF2.PdfReader(filepath)
            text = ""
            for page in reader.pages[:15]:
                text += page.extract_text()
            
            if action == "quiz":
                prompt = "Generate 5 MCQs from this text. Return ONLY a JSON array: [{'q': 'question', 'a': ['opt1', 'opt2', 'opt3', 'opt4'], 'correct': 0}]"
                response = ai_model.generate_content(f"{prompt} \n\n {text}")
                clean_json = response.text.replace('```json', '').replace('```', '').strip()
                session['pdf_quiz'] = json.loads(clean_json)
                return jsonify({"redirect": url_for('pdf_exam')})

            prompts = {
                "summary": "Provide a detailed yet clear summary of this text.",
                "topics": "List the most important technical topics and key concepts found in this text.",
                "simplify": "Explain these concepts in very simple words for a complete beginner."
            }

            response = ai_model.generate_content(f"{prompts[action]}: \n\n {text}")
            return jsonify({"result": response.text, "action": action})

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    return render_template('pdf_assistant.html')

@app.route('/pdf_exam')
@login_required
def pdf_exam():
    if 'pdf_quiz' not in session:
        return redirect(url_for('pdf_assistant'))
    return render_template('pdf_exam.html')

@app.route('/get_pdf_quiz')
@login_required
def get_pdf_quiz():
    return jsonify(session.get('pdf_quiz', []))

@app.route('/course/<course_name>')
@login_required
def course(course_name):
    display_name = course_name.replace('-', ' ').title()
    return render_template('course.html', course_name=display_name)

@app.route('/ai')
@login_required
def ai():
    return render_template('ai.html')

@app.route('/editor')
@login_required
def editor():
    return render_template('editor.html')

@app.route('/quiz/<course_name>')
@login_required
def quiz(course_name):
    return render_template('quiz.html', course_name=course_name)

@app.route('/ask', methods=['POST'])
@login_required
def ask():
    data = request.json
    try:
        response = ai_model.generate_content(f"Be concise: {data.get('prompt')}")
        return jsonify({"answer": response.text})
    except Exception as e:
        return jsonify({"answer": "AI is taking a quick break."})

@app.route('/generate_roadmap', methods=['POST'])
@login_required
def generate_roadmap():
    data = request.json
    prompt = f"Create a 4-week {data.get('skill')} roadmap for a {data.get('level')} level student. Keep it brief."
    try:
        response = ai_model.generate_content(prompt)
        current_user.roadmap = response.text
        db.session.commit()
        return jsonify({"roadmap": response.text})
    except:
        return jsonify({"roadmap": "AI Quota limited."})

@app.route('/generate_quiz', methods=['POST'])
@login_required
def generate_quiz():
    data = request.json
    topic = data.get('topic', 'Computer Science')
    prompt = f"Generate 5 MCQs about {topic}. Return JSON: [{{'q': 'q', 'a': ['a', 'b', 'c', 'd'], 'correct': 0}}]"
    
    try:
        response = ai_model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        return jsonify(json.loads(response.text))
    except Exception as e:
        return jsonify({"error": "Quota full."}), 500

@app.route('/update_xp', methods=['POST'])
@login_required
def update_xp():
    data = request.json
    score = data.get('score', 0)
    xp_to_add = score * 20
    
    current_user.total_questions += 5
    current_user.total_correct += score
    current_user.xp += xp_to_add
    
    today = datetime.utcnow().date()
    activity = Activity.query.filter_by(user_id=current_user.id, date=today).first()
    
    if activity:
        activity.xp_gained += xp_to_add
    else:
        activity = Activity(user_id=current_user.id, xp_gained=xp_to_add, date=today)
        db.session.add(activity)
    
    db.session.commit()
    return jsonify({"new_xp": current_user.xp, "success": True})

@app.route('/run_code', methods=['POST'])
@login_required
def run_code():
    code = request.json.get('code')
    try:
        result = subprocess.run(['python', '-c', code], capture_output=True, text=True, timeout=5)
        return jsonify({"output": result.stdout if result.stdout else result.stderr})
    except Exception as e:
        return jsonify({"output": str(e)})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)