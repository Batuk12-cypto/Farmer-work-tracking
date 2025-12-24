from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key'
DATABASE = 'farmer_tracker.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS work_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            work_type TEXT NOT NULL,
            hours REAL NOT NULL,
            rate REAL NOT NULL,
            client TEXT NOT NULL,
            total REAL NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')


# Ensure DB is initialized only once
db_initialized = False
@app.before_request
def setup():
    global db_initialized
    if not db_initialized:
        init_db()
        db_initialized = True

@app.route('/')
def home():
    return redirect(url_for('login'))


# Sign Up Route
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        with get_db() as db:
            try:
                db.execute('INSERT INTO users (name, email, password) VALUES (?, ?, ?)', (name, email, password))
                db.commit()
                flash('Account created! Please sign in.')
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                flash('Email/Phone already registered.')
    return render_template('signup.html')

# Sign In Route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        with get_db() as db:
            user = db.execute('SELECT * FROM users WHERE email = ? AND password = ?', (email, password)).fetchone()
            if user:
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid credentials.')
    return render_template('login.html')


# Dashboard Route
from functools import wraps

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# Dashboard Route with stats
@app.route('/dashboard')
@login_required
def dashboard():
    user_id = session['user_id']
    with get_db() as db:
        stats = db.execute('''SELECT 
                IFNULL(SUM(hours), 0) as total_hours,
                IFNULL(SUM(total), 0) as total_earnings,
                COUNT(DISTINCT client) as client_count,
                COUNT(DISTINCT work_type) as task_count
            FROM work_entries WHERE user_id = ?''', (user_id,)).fetchone()
        recent_entries = db.execute('SELECT * FROM work_entries WHERE user_id = ? ORDER BY date DESC LIMIT 5', (user_id,)).fetchall()
        work_type_data = db.execute('SELECT work_type, COUNT(*) as count FROM work_entries WHERE user_id = ? GROUP BY work_type', (user_id,)).fetchall()
        # Earnings over time (by month)
        earnings_rows = db.execute('''SELECT substr(date, 1, 7) as month, SUM(total) as earnings
                                      FROM work_entries WHERE user_id = ? GROUP BY month ORDER BY month''', (user_id,)).fetchall()
        earnings_over_time = {
            'labels': [row['month'] for row in earnings_rows],
            'data': [row['earnings'] for row in earnings_rows]
        }
    return render_template(
        'dashboard.html',
        user_name=session.get('user_name'),
        stats=stats,
        recent_entries=recent_entries,
        work_type_data=work_type_data,
        earnings_over_time=earnings_over_time,
        now=datetime.now()
    )

# Work Entry Route
@app.route('/work_entry', methods=['GET', 'POST'])
@login_required
def work_entry():
    user_id = session['user_id']
    if request.method == 'POST':
        date = request.form['date']
        work_type = request.form['work_type']
        hours = float(request.form['hours'])
        rate = float(request.form['rate'])
        client = request.form['client']
        total = hours * rate
        with get_db() as db:
            db.execute('''INSERT INTO work_entries (user_id, date, work_type, hours, rate, client, total) VALUES (?, ?, ?, ?, ?, ?, ?)''',
                       (user_id, date, work_type, hours, rate, client, total))
            db.commit()
        flash('Work entry added!')
        return redirect(url_for('work_entry'))
    with get_db() as db:
        entries = db.execute('SELECT * FROM work_entries WHERE user_id = ? ORDER BY date DESC', (user_id,)).fetchall()
    return render_template('work_entry.html', entries=entries)

# Work Records Route
@app.route('/work_records')
@login_required
def work_records():
    user_id = session['user_id']
    query = 'SELECT * FROM work_entries WHERE user_id = ?'
    params = [user_id]
    # Filters
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    client = request.args.get('client')
    work_type = request.args.get('work_type')
    if start_date:
        query += ' AND date >= ?'
        params.append(start_date)
    if end_date:
        query += ' AND date <= ?'
        params.append(end_date)
    if client:
        query += ' AND client LIKE ?'
        params.append(f'%{client}%')
    if work_type:
        query += ' AND work_type LIKE ?'
        params.append(f'%{work_type}%')
    query += ' ORDER BY date DESC'
    with get_db() as db:
        entries = db.execute(query, params).fetchall()
        total_amount = sum(entry['total'] for entry in entries) if entries else 0
    return render_template('work_records.html', entries=entries, total_amount=total_amount)

# Reports Route
@app.route('/reports')
@login_required
def reports():
    user_id = session['user_id']
    with get_db() as db:
        # Earnings over time (by month)
        earnings_rows = db.execute('''SELECT substr(date, 1, 7) as month, SUM(total) as earnings
                                      FROM work_entries WHERE user_id = ? GROUP BY month ORDER BY month''', (user_id,)).fetchall()
        earnings_over_time = {
            'labels': [row['month'] for row in earnings_rows],
            'data': [row['earnings'] for row in earnings_rows]
        }
        work_type_data = db.execute('SELECT work_type, COUNT(*) as count FROM work_entries WHERE user_id = ? GROUP BY work_type', (user_id,)).fetchall()
    return render_template('reports.html', earnings_over_time=earnings_over_time, work_type_data=work_type_data)

# Logout Route
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.')
    return redirect(url_for('login'))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
