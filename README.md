# ProjectFlow v2.0 Premium 🚀

A modern, professional Project and Task Management web application built with Flask, SQLAlchemy, and Plotly.

## ✨ Features
- **Modern Dashboard**: Real-time stats and interactive charts (Plotly).
- **Project Tracking**: Manage projects with progress bars and detailed views.
- **Task Management**: Lists and dynamic Kanban board for workflow optimization.
- **Excel Import**: Automatically populate your database from Excel files.
- **Security**: Built-in authentication and Role-Based Access Control (Admin/User).
- **Smart Alerts**: SweetAlert2 notifications and delayed item alerts in the top bar.
- **Search**: Instant filtering of projects and tasks.

## 🛠️ Technology Stack
- **Backend**: Python (Flask, Flask-SQLAlchemy, Flask-Login)
- **Database**: SQLite (SQLAlchemy ORM)
- **Frontend**: HTML5, Vanilla CSS (Premium Glassmorphism Design), JavaScript
- **Visualization**: Plotly.js
- **Icons**: Font Awesome 6.4

## 📦 Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/Aymen-dev-dz/PROJECT.git
   cd PROJECT
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python app.py
   ```

4. **Access the app**:
   Open `http://127.0.0.1:5000` in your browser.

## 🔑 Default Credentials
- **Username**: `admin`
- **Password**: `admin123`

## 📊 Excel Import Format
Your Excel file must contain two sheets:
1. **Projects**: Name, Description, Manager, Start, End, Status
2. **Tasks**: Project, Task, Priority, Status, Deadline

---
Developed by **Aymen-dev-dz**
"# project-flow" 
