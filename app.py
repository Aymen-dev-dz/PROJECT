from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, Project, Task, User
from datetime import datetime
import json
import plotly
import plotly.express as px
import pandas as pd
from functools import wraps

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///projects.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev-key-123'

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash("Access denied. Administrator rights required.", "error")
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

with app.app_context():
    db.create_all()
    if not User.query.filter_by(role='admin').first():
        admin = User(
            username='admin',
            password=generate_password_hash('admin123', method='pbkdf2:sha256'),
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()

@app.context_processor
def inject_globals():
    today = datetime.now().date()
    if current_user.is_authenticated:
        late_projects = Project.query.filter(Project.status == 'In Progress', Project.end_date < today).count()
        late_tasks = Task.query.filter(Task.status != 'Completed', Task.deadline < today).count()
        retards = late_projects + late_tasks
    else:
        retards = 0
    return {
        'today': today,
        'retards': retards
    }

def check_delays():
    today = datetime.now().date()
    # Update projects that are 'In Progress' but past end date to 'Delayed'
    projects = Project.query.filter(Project.status == 'In Progress').all()
    updated = False
    for p in projects:
        if p.end_date and p.end_date < today:
            p.status = 'Delayed'
            updated = True
    if updated:
        db.session.commit()

def create_empty_fig(title="No data"):
    fig = px.bar(title=title)
    fig.update_layout(xaxis={'visible': False}, yaxis={'visible': False})
    return fig

# --- AUTH ROUTES ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username')).first()
        if user and check_password_hash(user.password, request.form.get('password')):
            login_user(user)
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        flash('Invalid credentials', 'error')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- CORE ROUTES ---
@app.route('/')
@login_required
def index():
    check_delays()
    projects = Project.query.all()
    tasks = Task.query.all()
    
    total_p = len(projects)
    en_cours = Project.query.filter_by(status='In Progress').count()
    termines = Project.query.filter_by(status='Completed').count()
    retards_count = Project.query.filter_by(status='Delayed').count()
    
    if projects:
        df_prog = pd.DataFrame([{'Project': p.name, 'Progress': p.progress} for p in projects])
        fig_bar = px.bar(df_prog, x='Project', y='Progress', color='Progress',
                        range_y=[0, 100], color_continuous_scale='Viridis',
                        template='plotly_white')
    else:
        fig_bar = create_empty_fig("Create your first project!")
    
    chart_bar = json.dumps(fig_bar, cls=plotly.utils.PlotlyJSONEncoder)

    if tasks:
        df_tasks = pd.DataFrame([{'Status': t.status} for t in tasks])
        status_counts = df_tasks['Status'].value_counts().reset_index()
        status_counts.columns = ['Status', 'Count']
        fig_pie = px.pie(status_counts, names='Status', values='Count',
                        hole=0.4, color_discrete_sequence=px.colors.qualitative.Pastel,
                        template='plotly_white')
    else:
        fig_pie = create_empty_fig("No tasks")
        
    chart_pie = json.dumps(fig_pie, cls=plotly.utils.PlotlyJSONEncoder)

    return render_template('dashboard.html', 
                           total_p=total_p, en_cours=en_cours, termines=termines, retards=retards_count,
                           chart_bar=chart_bar, chart_pie=chart_pie)

@app.route('/projects', methods=['GET', 'POST'])
@login_required
def projects():
    if request.method == 'POST':
        if current_user.role != 'admin':
            flash("Unauthorized action.", "error")
            return redirect(url_for('projects'))
        name = request.form.get('name')
        desc = request.form.get('description')
        manager = request.form.get('manager')
        start = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
        end = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
        status = request.form.get('status')
        new_project = Project(name=name, description=desc, manager=manager, start_date=start, end_date=end, status=status)
        db.session.add(new_project)
        db.session.commit()
        flash('Project added!', 'success')
        return redirect(url_for('projects'))
    
    all_projects = Project.query.all()
    return render_template('projects.html', projects=all_projects)

@app.route('/project/<int:id>')
@login_required
def project_detail(id):
    p = Project.query.get_or_404(id)
    return render_template('project_detail.html', project=p)

@app.route('/project/edit/<int:id>', methods=['POST'])
@admin_required
def edit_project(id):
    p = Project.query.get_or_404(id)
    p.name = request.form.get('name')
    p.description = request.form.get('description')
    p.manager = request.form.get('manager')
    if request.form.get('start_date'):
        p.start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
    if request.form.get('end_date'):
        p.end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
    p.status = request.form.get('status')
    db.session.commit()
    flash('Project updated!', 'success')
    return redirect(url_for('projects'))

@app.route('/project/delete/<int:id>')
@admin_required
def delete_project(id):
    p = Project.query.get_or_404(id)
    db.session.delete(p)
    db.session.commit()
    flash('Project deleted!', 'success')
    return redirect(url_for('projects'))

# --- TASKS ---
@app.route('/tasks', methods=['GET', 'POST'])
@login_required
def tasks():
    if request.method == 'POST':
        project_id = request.form.get('project_id')
        name = request.form.get('name')
        prio = request.form.get('priority')
        stat = request.form.get('status')
        dead = datetime.strptime(request.form.get('deadline'), '%Y-%m-%d').date()
        new_task = Task(project_id=project_id, name=name, priority=prio, status=stat, deadline=dead)
        db.session.add(new_task)
        db.session.commit()
        flash('Task added!', 'success')
        return redirect(url_for('tasks'))
    all_projects = Project.query.all()
    all_tasks = Task.query.all()
    return render_template('tasks.html', projects=all_projects, tasks=all_tasks)

@app.route('/kanban')
@login_required
def kanban():
    tasks = Task.query.all()
    todo = [t for t in tasks if t.status == 'To Do']
    doing = [t for t in tasks if t.status == 'In Progress']
    done = [t for t in tasks if t.status == 'Completed']
    return render_template('kanban.html', todo=todo, doing=doing, done=done)

@app.route('/task/status/<int:id>')
@login_required
def update_task_status(id):
    t = Task.query.get_or_404(id)
    new_status = request.args.get('status')
    if new_status in ['To Do', 'In Progress', 'Completed']:
        t.status = new_status
        db.session.commit()
    next_page = request.args.get('next') or url_for('tasks')
    return redirect(next_page)

@app.route('/task/delete/<int:id>')
@login_required
def delete_task(id):
    t = Task.query.get_or_404(id)
    db.session.delete(t)
    db.session.commit()
    flash('Task deleted!', 'success')
    return redirect(url_for('tasks'))

@app.route('/import', methods=['POST'])
@admin_required
def import_excel():
    if 'file' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('projects'))
    file = request.files['file']
    if file.filename == '':
        return redirect(url_for('projects'))
    if file and (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
        try:
            df_projects = pd.read_excel(file, sheet_name='Projects')
            for _, row in df_projects.iterrows():
                existing = Project.query.filter_by(name=row['Name']).first()
                if not existing:
                    new_p = Project(name=row['Name'], description=row.get('Description', ''), manager=row.get('Manager', ''),
                        start_date=pd.to_datetime(row['Start']).date(), end_date=pd.to_datetime(row['End']).date(), status=row.get('Status', 'In Progress'))
                    db.session.add(new_p)
            db.session.commit()
            file.seek(0)
            df_tasks = pd.read_excel(file, sheet_name='Tasks')
            for _, row in df_tasks.iterrows():
                project = Project.query.filter_by(name=row['Project']).first()
                if project:
                    new_t = Task(project_id=project.id, name=row['Task'], priority=row.get('Priority', 'Medium'),
                        status=row.get('Status', 'To Do'), deadline=pd.to_datetime(row['Deadline']).date())
                    db.session.add(new_t)
            db.session.commit()
            flash('Import successful!', 'success')
        except Exception as e:
            flash(f'Error: {str(e)}', 'error')
    return redirect(url_for('projects'))

if __name__ == '__main__':
    app.run(debug=True)
