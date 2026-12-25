import sqlite3

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import (
    generate_password_hash, check_password_hash
)
from database import get_db_connection, init_db
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

init_db()

VALID_STATUSES = ['Pending', 'In Progress', 'Completed']
VALID_PRIORITIES = ['Low', 'Medium', 'High']


# HOME
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


# REGISTER
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']

        if not username or not email or len(password) < 8:
            flash('Enter valid details. Password needs 8 characters.', 'error')
            return redirect(url_for('register'))

        conn = get_db_connection()

        try:
            conn.execute(
                """INSERT INTO users (username, email, password)
                   VALUES (?, ?, ?)""",
                (username, email, generate_password_hash(password))
            )
            conn.commit()
            flash('Registration successful!', 'success')
            return redirect(url_for('login'))

        except sqlite3.IntegrityError:
            flash('Email already registered!', 'error')

        finally:
            conn.close()

    return render_template('register.html')


# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))

        flash('Invalid email or password!', 'error')

    return render_template('login.html')


# DASHBOARD

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    tasks = conn.execute(
        """SELECT * FROM tasks
           WHERE user_id = ?
           ORDER BY
               CASE status
                   WHEN 'Pending' THEN 1
                   WHEN 'In Progress' THEN 2
                   ELSE 3
               END,
               due_date ASC,
               id DESC""",
        (session['user_id'],)
    ).fetchall()

    conn.close()

    total = len(tasks)
    completed = sum(t['status'] == 'Completed' for t in tasks)
    pending = sum(t['status'] == 'Pending' for t in tasks)
    progress = sum(t['status'] == 'In Progress' for t in tasks)

    completion_percent = round(
        (completed / total) * 100
    ) if total else 0

    from datetime import date
    today = date.today().isoformat()

    
    overdue = sum(
        1 for t in tasks
        if t['due_date'] is not None
        and t['due_date'] != ''
        and t['due_date'] < today
        and t['status'] != 'Completed'
    )


    return render_template(
        'dashboard.html',
        username=session['username'],
        tasks=tasks,
        total=total,
        completed=completed,
        pending=pending,
        progress=progress,
        completion_percent=completion_percent,
        overdue=overdue,
        today=today
    )

# ADD TASK
@app.route('/add-task', methods=['GET', 'POST'])
def add_task():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'Medium')
        status = request.form.get('status', 'Pending')
        due_date = request.form.get('due_date') or None

        if not title:
            flash('Task title is required!', 'error')
            return redirect(url_for('add_task'))

        if priority not in VALID_PRIORITIES or status not in VALID_STATUSES:
            flash('Invalid priority or status.', 'error')
            return redirect(url_for('add_task'))

        conn = get_db_connection()

        conn.execute(
            """INSERT INTO tasks
               (user_id, title, description, priority, status, due_date)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                session['user_id'], title, description,
                priority, status, due_date
            )
        )

        conn.commit()
        conn.close()

        flash('Task added successfully!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('add_task.html')


# EDIT TASK
@app.route('/edit-task/<int:task_id>', methods=['GET', 'POST'])
def edit_task(task_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    task = conn.execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session['user_id'])
    ).fetchone()

    if not task:
        conn.close()
        flash('Task not found!', 'error')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'Medium')
        status = request.form.get('status', 'Pending')
        due_date = request.form.get('due_date') or None

        if not title or priority not in VALID_PRIORITIES or status not in VALID_STATUSES:
            conn.close()
            flash('Please enter valid task details.', 'error')
            return redirect(url_for('edit_task', task_id=task_id))

        conn.execute(
            """UPDATE tasks
               SET title = ?, description = ?, priority = ?,
                   status = ?, due_date = ?
               WHERE id = ? AND user_id = ?""",
            (
                title, description, priority, status,
                due_date, task_id, session['user_id']
            )
        )

        conn.commit()
        conn.close()

        flash('Task updated successfully!', 'success')
        return redirect(url_for('dashboard'))

    conn.close()
    return render_template('edit_task.html', task=task)


# DELETE TASK
@app.route('/delete-task/<int:task_id>', methods=['POST'])
def delete_task(task_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session['user_id'])
    )

    conn.commit()
    conn.close()

    flash('Task deleted successfully!', 'success')
    return redirect(url_for('dashboard'))


# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


if __name__ == '__main__':
    app.run(debug=True)
