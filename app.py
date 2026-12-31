import os
import secrets
import sqlite3
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import STATUSES, linear_search, login_required, validate_application, sort_applications

app = Flask(__name__)
# Set SECRET_KEY in the environment to keep sessions across restarts.
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
DATABASE = os.environ.get('DATABASE_PATH') or os.path.join(app.root_path, 'database.db')

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

with app.app_context():
    with open(os.path.join(app.root_path, 'schema.sql'), encoding='utf-8') as schema:
        get_db().executescript(schema.read())
    get_db().commit()

@app.before_request
def csrf_protection():
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_urlsafe(32)
    if request.method == 'POST':
        token = request.form.get('csrf_token', '')
        if not secrets.compare_digest(token, session['csrf_token']):
            abort(400)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or len(username) > 50 or len(password) < 8 or len(password) > 128:
            flash('Enter a username of up to 50 characters and a password of 8 to 128 characters.')
        elif password != request.form.get('confirm', ''):
            flash('Passwords do not match.')
        else:
            try:
                get_db().execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', (username, generate_password_hash(password)))
                get_db().commit()
                flash('Account created. Please log in.')
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                flash('That username is already in use.')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        user = get_db().execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if user and check_password_hash(user['password_hash'], request.form.get('password', '')):
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        flash('Incorrect username or password.')
    return render_template('login.html')

@app.post('/logout')
@login_required
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.get('/')
@login_required
def index():
    query = request.args.get('q', '').strip()
    rows = get_db().execute('SELECT * FROM applications WHERE user_id = ?', (session['user_id'],)).fetchall()
    return render_template('dashboard.html', applications=sort_applications(linear_search(rows, query)), query=query)

@app.get('/board')
@login_required
def board():
    rows = get_db().execute('SELECT * FROM applications WHERE user_id = ?', (session['user_id'],)).fetchall()
    groups = {status: [] for status in STATUSES}
    for row in sort_applications(rows):
        groups[row['status']].append(row)
    return render_template('board.html', groups=groups, statuses=STATUSES)

def owned_application(application_id):
    item = get_db().execute('SELECT * FROM applications WHERE id = ? AND user_id = ?', (application_id, session['user_id'])).fetchone()
    if item is None:
        abort(404)
    return item

@app.route('/applications/new', methods=['GET', 'POST'])
@login_required
def add_application():
    if request.method == 'POST':
        error = validate_application(request.form)
        if error:
            flash(error)
            return render_template('form.html', item=request.form, statuses=STATUSES, editing=False)
        data = request.form
        db = get_db()
        cursor = db.execute('INSERT INTO applications (user_id, company, job_title, applied_date, status, notes) VALUES (?, ?, ?, ?, ?, ?)', (session['user_id'], data['company'].strip(), data['job_title'].strip(), data['applied_date'], data['status'], data.get('notes', '').strip()))
        db.execute('INSERT INTO status_updates (application_id, old_status, new_status) VALUES (?, ?, ?)', (cursor.lastrowid, None, data['status']))
        db.commit()
        flash('Application added.')
        return redirect(url_for('index'))
    return render_template('form.html', item={}, statuses=STATUSES, editing=False)

@app.route('/applications/<int:application_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_application(application_id):
    item = owned_application(application_id)
    if request.method == 'POST':
        error = validate_application(request.form)
        if error:
            flash(error)
            return render_template('form.html', item=request.form, statuses=STATUSES, editing=True)
        data = request.form
        db = get_db()
        db.execute('UPDATE applications SET company = ?, job_title = ?, applied_date = ?, status = ?, notes = ? WHERE id = ? AND user_id = ?', (data['company'].strip(), data['job_title'].strip(), data['applied_date'], data['status'], data.get('notes', '').strip(), application_id, session['user_id']))
        if data['status'] != item['status']:
            db.execute('INSERT INTO status_updates (application_id, old_status, new_status) VALUES (?, ?, ?)', (application_id, item['status'], data['status']))
        db.commit()
        flash('Application updated.')
        return redirect(url_for('index'))
    return render_template('form.html', item=item, statuses=STATUSES, editing=True)

@app.post('/applications/<int:application_id>/delete')
@login_required
def delete_application(application_id):
    owned_application(application_id)
    get_db().execute('DELETE FROM applications WHERE id = ? AND user_id = ?', (application_id, session['user_id']))
    get_db().commit()
    flash('Application deleted.')
    return redirect(url_for('index'))

@app.get('/statistics')
@login_required
def statistics():
    db = get_db()
    counts = db.execute('SELECT status, COUNT(*) AS total FROM applications WHERE user_id = ? GROUP BY status', (session['user_id'],)).fetchall()
    history = db.execute('SELECT s.old_status, s.new_status, s.updated_at, a.company, a.job_title FROM status_updates AS s JOIN applications AS a ON s.application_id = a.id WHERE a.user_id = ? ORDER BY s.id DESC LIMIT 10', (session['user_id'],)).fetchall()
    totals = {row['status']: row['total'] for row in counts}
    return render_template('statistics.html', totals=totals, statuses=STATUSES, history=history)

if __name__ == '__main__':
    app.run()
