import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = os.environ.get('SECRET_KEY', 'dev_secret_key')

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, 'portfolio.db')

def get_db():
    conn = getattr(g, '_conn', None)
    if conn is None:
        conn = g._conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
    ''')
    conn.commit()
    conn.close()

@app.before_first_request
def _init():
    init_db()

@app.teardown_appcontext
def close_conn(exc):
    conn = getattr(g, '_conn', None)
    if conn is not None:
        conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        password2 = request.form.get('password2', '')
        if not username or not email or not password:
            error = 'Please fill all required fields.'
        elif password != password2:
            error = 'Passwords do not match.'
        else:
            db = get_db()
            try:
                db.execute(
                    "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                    (username, email, generate_password_hash(password))
                )
                db.commit()
                user = db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
                session['user_id'] = user['id']
                return redirect(url_for('dashboard'))
            except sqlite3.IntegrityError:
                error = 'Username or email already taken.'
    return render_template('register.html', error=error)

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password = request.form.get('password', '')
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (identifier, identifier)
        ).fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            return redirect(url_for('dashboard'))
        else:
            error = 'Invalid credentials.'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

def current_user():
    uid = session.get('user_id')
    if not uid:
        return None
    db = get_db()
    return db.execute("SELECT id, username, email FROM users WHERE id = ?", (uid,)).fetchone()

@app.route('/dashboard')
def dashboard():
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    # sample static portfolio items shown in template
    items = [
        {'title': 'Project Alpha', 'desc': 'A sleek web app.', 'tags': ['Flask', 'HTML5']},
        {'title': 'Design System', 'desc': 'Modern UI components.', 'tags': ['CSS', 'Design']},
        {'title': 'Data Viz', 'desc': 'Interactive charts.', 'tags': ['Python', 'D3']}
    ]
    return render_template('dashboard.html', user=user, items=items)

if __name__ == '__main__':
    host = os.environ.get('FLASK_RUN_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_RUN_PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    print(f"Starting app on http://{host}:{port} (debug={debug})")
    app.run(host=host, port=port, debug=debug)
