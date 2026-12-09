# TaskFlow - Project & Task Management System

TaskFlow is a web-based Project and Task Management System developed using Python and Django.

## Features

- User Authentication and Profile Management
- Role-Based Access Control
- Admin, Project Manager and Team Member Roles
- Project and Task Management
- Task Assignment and Priority Management
- Task Comments and File Attachments
- Notifications and Activity Tracking
- Dashboard with Statistics
- Search, Filter and Sorting
- Project Progress Reports
- User Performance Reports
- PDF Report Downloads

## Technologies Used

- Python
- Django
- SQLite
- HTML
- CSS
- JavaScript
- Pillow
- ReportLab

## User Roles

| Role | Permissions |
|---|---|
| Admin | Full system access |
| Project Manager | Manage projects, tasks and reports |
| Team Member | View assigned tasks, comments and attachments |

## Installation

1. Clone the repository.
2. Create virtual environment: `py -m venv venv`
3. Activate: `.\venv\Scripts\Activate.ps1`
4. Install dependencies: `py -m pip install -r requirements.txt`
5. Create a `.env` file with your own SECRET_KEY, DEBUG and ALLOWED_HOSTS.
6. Apply migrations: `py manage.py migrate`
7. Create admin: `py manage.py createsuperuser`
8. Start server: `py manage.py runserver`

Open http://127.0.0.1:8000/

## Run Tests

`py manage.py test`

## Security

- Never upload your `.env` file.
- Database and media files are excluded from Git.
- Use HTTPS and DEBUG=False in production.

## Developer

**Vinayak Kamble**

Python | Django | SQL | Full Stack Development
