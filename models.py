from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='user') # 'admin' or 'user'

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    manager = db.Column(db.String(100))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    status = db.Column(db.String(20), default='En cours')
    tasks = db.relationship('Task', backref='project', lazy=True, cascade="all, delete-orphan")

    @property
    def progress(self):
        if not self.tasks:
            return 0
        completed = sum(1 for task in self.tasks if task.status == 'Terminé')
        return int((completed / len(self.tasks)) * 100)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    priority = db.Column(db.String(20))
    status = db.Column(db.String(20), default='À faire')
    deadline = db.Column(db.Date)
