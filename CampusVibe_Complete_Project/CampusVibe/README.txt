==================================================
              CAMPUSVIBE
       SMART COLLEGE EVENT MANAGEMENT
==================================================

PROJECT DESCRIPTION
-------------------

CampusVibe is a web-based Smart College Event
Management System developed to manage college
events and student participation.

The system provides separate access for students,
event organizers and administrators.


TECHNOLOGIES USED
-----------------

Frontend:
- HTML
- CSS
- JavaScript
- Bootstrap (if used in templates)

Backend:
- Python
- Flask

Database:
- SQLite (Local Development)
- PostgreSQL (Production Deployment)

Libraries:
- Flask-SQLAlchemy
- Werkzeug
- QR Code
- ReportLab
- Gunicorn


PROJECT STRUCTURE
-----------------

CampusVibe/
|
|-- app.py
|-- requirements.txt
|-- README.txt
|
|-- instance/
|   |-- campusvibe.db
|
|-- certificates/
|
|-- qr_codes/
|
|-- static/
|   |-- css/
|   |-- js/
|   |-- uploads/
|
|-- templates/
    |-- base.html
    |-- index.html
    |-- about.html
    |-- login.html
    |-- signup.html
    |-- events.html
    |-- event_detail.html
    |-- student_dashboard.html
    |-- organizer_dashboard.html
    |-- admin_dashboard.html
    |-- event_form.html
    |-- users.html
    |-- contact.html
    |-- message.html


FEATURES
--------

1. Student Registration and Login
2. Student Dashboard
3. Event Browsing
4. Event Registration
5. Organizer Dashboard
6. Event Creation and Management
7. Admin Dashboard
8. Event Approval and Rejection
9. User Role Management
10. QR Code Digital Event Pass
11. Attendance Check-in
12. PDF Participation Certificate
13. Event Feedback


LOCAL SETUP
-----------

Step 1: Open the project folder in VS Code.

Step 2: Open the terminal.

Step 3: Create a virtual environment.

Command:

python -m venv venv


Step 4: Activate the environment.

Windows:

venv\Scripts\activate


Step 5: Install dependencies.

Command:

pip install -r requirements.txt


Step 6: Run the application.

Command:

python app.py


Step 7: Open the website in browser.

http://127.0.0.1:5000