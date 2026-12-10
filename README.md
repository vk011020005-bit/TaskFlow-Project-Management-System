# TaskFlow - Project and Task Management System

A web-based Project and Task Management System developed using Python and Django.

## Features
- User Registration, Login and Authentication
- Role-Based Access Control
- Admin, Project Manager and Team Member Roles
- Project Creation and Management
- Task Assignment and Tracking
- Task Priority and Status Management
- Task Comments and File Attachments
- Notifications and Activity Tracking
- Dashboard with Statistics
- Search, Filter and Sorting
- Project Progress Reports
- User Performance Reports
- PDF Report Generation

## User Roles

| Role | Permissions |
|---|---|
| Admin | Full system access and user management |
| Project Manager | Manage projects, tasks and reports |
| Team Member | View assigned tasks, comments and attachments |

## Technologies Used

Python, Django, SQLite, HTML5, CSS3, JavaScript, Pillow, ReportLab.

## Screenshots

### Dashboard
![TaskFlow Dashboard](screenshots/dashboard.png)

## Installation

1. Clone the repository:
   `git clone https://github.com/vk011020005-bit/TaskFlow-Project-Management-System.git`

2. Open the project folder:
   `cd TaskFlow-Project-Management-System`

3. Create and activate virtual environment:
   `py -m venv venv`
   `.\venv\Scripts\Activate.ps1`

4. Install dependencies:
   `py -m pip install -r requirements.txt`

5. Apply migrations:
   `py manage.py migrate`

6. Create admin account:
   `py manage.py createsuperuser`

7. Start the server:
   `py manage.py runserver`

Open: http://127.0.0.1:8000/

## Project Status

Currently configured for local development. Not yet deployed online.

## About

TaskFlow demonstrates Django web development, database management, authentication, role-based access control and reporting features.
