CAMPUSVIBE - College Event Management System
=============================================

1) Extract the ZIP file.
2) Open the CampusVibe folder in VS Code.
3) Open Terminal in VS Code.
4) Create and activate virtual environment (Windows):

   python -m venv venv
   venv\Scripts\activate

5) Install dependencies:

   pip install -r requirements.txt

6) Run:

   python app.py

7) Open http://127.0.0.1:5000

DEMO ADMIN LOGIN
Email: admin@campusvibe.local
Password: Admin@12345

IMPORTANT:
- Change the demo admin password and SECRET_KEY before deployment.
- Admin can promote a registered user to Organizer from Admin > Manage Users.
- Organizers submit event proposals; admin approves them.
- QR check-in is performed by opening the QR pass link while logged in as the event's organizer or admin.
- Certificates are unlocked after attendance is marked.
- This is a functional academic starter project. Configure production security, HTTPS,
  backups, email delivery and real QR scanner hardware/workflow before public deployment.
