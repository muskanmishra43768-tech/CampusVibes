
import os
import io
from datetime import datetime, date
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, send_file, abort
)

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from itsdangerous import URLSafeSerializer, BadSignature
import qrcode
from reportlab.pdfgen import canvas


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "campusvibe-development-secret-change-before-deployment"
)

database_url = os.environ.get("DATABASE_URL")

if database_url:
    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://", "postgresql://", 1
        )

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url

else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///campusvibe.db"

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

app.config["UPLOAD_FOLDER"] = os.path.join(
    app.root_path, "static", "uploads"
)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(os.path.join(app.root_path, "qr_codes"), exist_ok=True)
os.makedirs(os.path.join(app.root_path, "certificates"), exist_ok=True)


# ==========================================
# DATABASE
# ==========================================

db = SQLAlchemy(app)

signer = URLSafeSerializer(
    app.config["SECRET_KEY"],
    salt="campusvibe-pass"
)


# ==========================================
# DATABASE MODELS
# ==========================================

class User(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        default="student",
        nullable=False
    )

    college = db.Column(
        db.String(150),
        default="My College"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


class Event(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(
        db.String(160),
        nullable=False
    )

    category = db.Column(
        db.String(60),
        default="Other"
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    venue = db.Column(
        db.String(160),
        nullable=False
    )

    event_date = db.Column(
        db.Date,
        nullable=False
    )

    event_time = db.Column(
        db.String(30),
        default="10:00 AM"
    )

    capacity = db.Column(
        db.Integer,
        default=100
    )

    image = db.Column(db.String(255))

    status = db.Column(
        db.String(20),
        default="approved"
    )

    organizer_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    organizer = db.relationship(
        "User",
        backref="organized_events"
    )


class Registration(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("event.id"),
        nullable=False
    )

    team_name = db.Column(db.String(120))

    attended = db.Column(
        db.Boolean,
        default=False
    )

    registered_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    user = db.relationship(
        "User",
        backref="registrations"
    )

    event = db.relationship(
        "Event",
        backref="registrations"
    )

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "event_id",
            name="unique_user_event"
        ),
    )


class Feedback(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("event.id"),
        nullable=False
    )

    rating = db.Column(
        db.Integer,
        nullable=False
    )

    comment = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    user = db.relationship("User")

    event = db.relationship("Event")


# ==========================================
# CURRENT USER
# ==========================================

def current_user():

    uid = session.get("user_id")

    return db.session.get(User, uid) if uid else None


@app.context_processor
def inject_globals():

    return {
        "current_user": current_user(),
        "today": date.today()
    }


# ==========================================
# LOGIN DECORATORS
# ==========================================

def login_required(fn):

    @wraps(fn)
    def wrapper(*args, **kwargs):

        if not current_user():

            flash(
                "Please log in to continue.",
                "warning"
            )

            return redirect(url_for("login"))

        return fn(*args, **kwargs)

    return wrapper


def roles_required(*roles):

    def decorator(fn):

        @wraps(fn)
        def wrapper(*args, **kwargs):

            user = current_user()

            if not user:

                return redirect(url_for("login"))

            if user.role not in roles:

                abort(403)

            return fn(*args, **kwargs)

        return wrapper

    return decorator


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def index():

    events = Event.query.filter_by(
        status="approved"
    ).order_by(
        Event.event_date.asc()
    ).limit(6).all()

    return render_template(
        "index.html",
        events=events
    )


# ==========================================
# ABOUT PAGE
# ==========================================

@app.route("/about")
def about():

    return render_template("about.html")


# ==========================================
# EXPLORE EVENTS
# ==========================================

@app.route("/events")
def events():

    q = request.args.get("q", "").strip()

    category = request.args.get(
        "category", ""
    ).strip()

    query = Event.query.filter_by(
        status="approved"
    )

    if q:

        query = query.filter(
            Event.title.ilike(f"%{q}%") |
            Event.description.ilike(f"%{q}%")
        )

    if category:

        query = query.filter_by(
            category=category
        )

    all_events = query.order_by(
        Event.event_date.asc()
    ).all()

    categories = [
        "Technical",
        "Cultural",
        "Sports",
        "Workshop",
        "Seminar",
        "Other"
    ]

    return render_template(
        "events.html",
        events=all_events,
        categories=categories,
        q=q,
        selected_category=category
    )


# ==========================================
# EVENT DETAILS
# ==========================================

@app.route("/event/<int:event_id>")
def event_detail(event_id):

    event = Event.query.get_or_404(event_id)

    if event.status != "approved":

        user = current_user()

        if not user or user.role != "admin":

            abort(404)

    registered = False

    if current_user():

        registered = Registration.query.filter_by(
            user_id=current_user().id,
            event_id=event.id
        ).first() is not None

    return render_template(
        "event_detail.html",
        event=event,
        registered=registered
    )


# ==========================================
# STUDENT SIGNUP
# ==========================================

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).lower().strip()

        password = request.form.get(
            "password", ""
        )

        college = request.form.get(
            "college", "My College"
        ).strip() or "My College"

        if not name or not email or len(password) < 8:

            flash(
                "Enter your name, valid email and a password of at least 8 characters.",
                "danger"
            )

        elif User.query.filter_by(email=email).first():

            flash(
                "This email is already registered.",
                "danger"
            )

        else:

            user = User(
                name=name,
                email=email,
                password_hash=generate_password_hash(password),
                college=college,
                role="student"
            )

            db.session.add(user)
            db.session.commit()

            flash(
                "Account created! Please log in.",
                "success"
            )

            return redirect(url_for("login"))

    return render_template("signup.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).lower().strip()

        password = request.form.get(
            "password", ""
        )

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(
            user.password_hash,
            password
        ):

            session.clear()

            session["user_id"] = user.id

            flash(
                f"Welcome back, {user.name}!",
                "success"
            )

            return redirect(url_for("dashboard"))

        flash(
            "Incorrect email or password.",
            "danger"
        )

    return render_template("login.html")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(url_for("index"))


# ==========================================
# DASHBOARD REDIRECTION
# ==========================================

@app.route("/dashboard")
@login_required
def dashboard():

    user = current_user()

    if user.role == "admin":

        return redirect(
            url_for("admin_dashboard")
        )

    if user.role == "organizer":

        return redirect(
            url_for("organizer_dashboard")
        )

    registrations = Registration.query.filter_by(
        user_id=user.id
    ).order_by(
        Registration.registered_at.desc()
    ).all()

    return render_template(
        "student_dashboard.html",
        registrations=registrations
    )


# ==========================================
# EVENT REGISTRATION
# ==========================================

@app.route(
    "/event/<int:event_id>/register",
    methods=["POST"]
)
@login_required
@roles_required("student")
def register_event(event_id):

    event = Event.query.get_or_404(event_id)

    if event.status != "approved":

        abort(404)

    if event.event_date < date.today():

        flash(
            "Registration for this event is closed.",
            "warning"
        )

    elif Registration.query.filter_by(
        user_id=current_user().id,
        event_id=event.id
    ).first():

        flash(
            "You are already registered for this event.",
            "info"
        )

    elif len(event.registrations) >= event.capacity:

        flash(
            "Sorry, this event is full.",
            "danger"
        )

    else:

        reg = Registration(
            user_id=current_user().id,
            event_id=event.id,
            team_name=request.form.get(
                "team_name", ""
            ).strip() or None
        )

        db.session.add(reg)
        db.session.commit()

        flash(
            "Registration successful! Your digital pass is ready in My Events.",
            "success"
        )

    return redirect(
        url_for(
            "event_detail",
            event_id=event.id
        )
    )


# ==========================================
# MY EVENTS
# ==========================================

@app.route("/my-events")
@login_required
@roles_required("student")
def my_events():

    registrations = Registration.query.filter_by(
        user_id=current_user().id
    ).order_by(
        Registration.registered_at.desc()
    ).all()

    return render_template(
        "student_dashboard.html",
        registrations=registrations
    )


# ==========================================
# DIGITAL QR PASS
# ==========================================

@app.route("/pass/<int:registration_id>")
@login_required
def digital_pass(registration_id):

    reg = Registration.query.get_or_404(
        registration_id
    )

    user = current_user()

    if (
        user.role != "admin"
        and reg.user_id != user.id
        and reg.event.organizer_id != user.id
    ):

        abort(403)

    token = signer.dumps({
        "registration_id": reg.id
    })

    qr = qrcode.make(
        url_for(
            "checkin",
            token=token,
            _external=True
        )
    )

    buf = io.BytesIO()

    qr.save(buf, format="PNG")

    buf.seek(0)

    return send_file(
        buf,
        mimetype="image/png",
        as_attachment=False,
        download_name=f"campusvibe-pass-{reg.id}.png"
    )


# ==========================================
# QR ATTENDANCE CHECK-IN
# ==========================================

@app.route("/checkin")
@login_required
@roles_required("admin", "organizer")
def checkin():

    token = request.args.get("token", "")

    try:

        data = signer.loads(token)

    except BadSignature:

        flash(
            "Invalid QR pass.",
            "danger"
        )

        return redirect(
            url_for("dashboard")
        )

    reg = Registration.query.get_or_404(
        data.get("registration_id")
    )

    if (
        current_user().role == "organizer"
        and reg.event.organizer_id != current_user().id
    ):

        abort(403)

    reg.attended = True

    db.session.commit()

    flash(
        f"Attendance marked for {reg.user.name} — {reg.event.title}.",
        "success"
    )

    if current_user().role == "organizer":

        return redirect(
            url_for("organizer_dashboard")
        )

    return redirect(
        url_for("admin_dashboard")
    )


# ==========================================
# PDF CERTIFICATE
# ==========================================

@app.route("/certificate/<int:registration_id>")
@login_required
def certificate(registration_id):

    reg = Registration.query.get_or_404(
        registration_id
    )

    if (
        reg.user_id != current_user().id
        and current_user().role != "admin"
    ):

        abort(403)

    if not reg.attended:

        flash(
            "Certificate becomes available after attendance is marked.",
            "warning"
        )

        return redirect(
            url_for("my_events")
        )

    buffer = io.BytesIO()

    pdf = canvas.Canvas(
        buffer,
        pagesize=(842, 595)
    )

    pdf.setFillColorRGB(
        0.98, 0.94, 0.88
    )

    pdf.rect(
        0, 0, 842, 595,
        fill=1, stroke=0
    )

    pdf.setStrokeColorRGB(
        0.72, 0.31, 0.20
    )

    pdf.setLineWidth(5)

    pdf.rect(
        25, 25, 792, 545,
        fill=0, stroke=1
    )

    pdf.setFillColorRGB(
        0.35, 0.17, 0.12
    )

    pdf.setFont(
        "Helvetica-Bold", 34
    )

    pdf.drawCentredString(
        421, 475,
        "CERTIFICATE OF PARTICIPATION"
    )

    pdf.setFont(
        "Helvetica", 18
    )

    pdf.drawCentredString(
        421, 405,
        "This certificate is proudly presented to"
    )

    pdf.setFont(
        "Helvetica-Bold", 30
    )

    pdf.drawCentredString(
        421, 350,
        reg.user.name
    )

    pdf.setFont(
        "Helvetica", 17
    )

    pdf.drawCentredString(
        421, 295,
        f"For participating in {reg.event.title}"
    )

    pdf.drawCentredString(
        421, 265,
        f"at {reg.event.venue} on {reg.event.event_date.strftime('%d %B %Y')}"
    )

    pdf.setFont(
        "Helvetica-Oblique", 13
    )

    pdf.drawCentredString(
        421, 115,
        "CampusVibe - Discover. Participate. Celebrate."
    )

    pdf.save()

    buffer.seek(0)

    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"certificate-{reg.id}.pdf"
    )


# ==========================================
# ORGANIZER DASHBOARD
# ==========================================

@app.route("/organizer")
@login_required
@roles_required("organizer", "admin")
def organizer_dashboard():

    user = current_user()

    if user.role == "admin":

        query = Event.query

    else:

        query = Event.query.filter_by(
            organizer_id=user.id
        )

    own_events = query.order_by(
        Event.created_at.desc()
    ).all()

    return render_template(
        "organizer_dashboard.html",
        events=own_events
    )


# ==========================================
# CREATE EVENT
# ==========================================

@app.route(
    "/organizer/event/new",
    methods=["GET", "POST"]
)
@login_required
@roles_required("organizer", "admin")
def create_event():

    if request.method == "POST":

        try:

            event_date = datetime.strptime(
                request.form.get("event_date", ""),
                "%Y-%m-%d"
            ).date()

            capacity = max(
                1,
                int(request.form.get("capacity", 100))
            )

        except (ValueError, TypeError):

            flash(
                "Please enter a valid date and capacity.",
                "danger"
            )

            return render_template(
                "event_form.html",
                event=None
            )

        event = Event(

            title=request.form.get(
                "title", ""
            ).strip(),

            category=request.form.get(
                "category", "Other"
            ),

            description=request.form.get(
                "description", ""
            ).strip(),

            venue=request.form.get(
                "venue", ""
            ).strip(),

            event_date=event_date,

            event_time=request.form.get(
                "event_time", "10:00 AM"
            ),

            capacity=capacity,

            organizer_id=current_user().id,

            status=(
                "approved"
                if current_user().role == "admin"
                else "pending"
            )
        )

        if not all([
            event.title,
            event.description,
            event.venue
        ]):

            flash(
                "Please complete all required fields.",
                "danger"
            )

        else:

            db.session.add(event)

            db.session.commit()

            flash(
                "Event created."
                if event.status == "approved"
                else "Proposal submitted for admin approval.",
                "success"
            )

            return redirect(
                url_for("dashboard")
            )

    return render_template(
        "event_form.html",
        event=None
    )


# ==========================================
# EDIT EVENT
# ==========================================

@app.route(
    "/organizer/event/<int:event_id>/edit",
    methods=["GET", "POST"]
)
@login_required
@roles_required("organizer", "admin")
def edit_event(event_id):

    event = Event.query.get_or_404(
        event_id
    )

    if (
        current_user().role != "admin"
        and event.organizer_id != current_user().id
    ):

        abort(403)

    if request.method == "POST":

        try:

            event.event_date = datetime.strptime(
                request.form.get("event_date", ""),
                "%Y-%m-%d"
            ).date()

            event.capacity = max(
                1,
                int(request.form.get("capacity", 100))
            )

        except ValueError:

            flash(
                "Invalid date or capacity.",
                "danger"
            )

            return render_template(
                "event_form.html",
                event=event
            )

        event.title = request.form.get(
            "title", ""
        ).strip()

        event.category = request.form.get(
            "category", "Other"
        )

        event.description = request.form.get(
            "description", ""
        ).strip()

        event.venue = request.form.get(
            "venue", ""
        ).strip()

        event.event_time = request.form.get(
            "event_time", "10:00 AM"
        )

        db.session.commit()

        flash(
            "Event updated.",
            "success"
        )

        return redirect(
            url_for("organizer_dashboard")
        )

    return render_template(
        "event_form.html",
        event=event
    )


# ==========================================
# DELETE EVENT
# ==========================================

@app.route(
    "/organizer/event/<int:event_id>/delete",
    methods=["POST"]
)
@login_required
@roles_required("organizer", "admin")
def delete_event(event_id):

    event = Event.query.get_or_404(
        event_id
    )

    if (
        current_user().role != "admin"
        and event.organizer_id != current_user().id
    ):

        abort(403)

    Registration.query.filter_by(
        event_id=event.id
    ).delete()

    Feedback.query.filter_by(
        event_id=event.id
    ).delete()

    db.session.delete(event)

    db.session.commit()

    flash(
        "Event deleted.",
        "success"
    )

    return redirect(
        url_for("organizer_dashboard")
    )


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin")
@login_required
@roles_required("admin")
def admin_dashboard():

    stats = {

        "students": User.query.filter_by(
            role="student"
        ).count(),

        "organizers": User.query.filter_by(
            role="organizer"
        ).count(),

        "events": Event.query.count(),

        "registrations": Registration.query.count(),

        "pending": Event.query.filter_by(
            status="pending"
        ).count()
    }

    pending_events = Event.query.filter_by(
        status="pending"
    ).order_by(
        Event.created_at.desc()
    ).all()

    recent_regs = Registration.query.order_by(
        Registration.registered_at.desc()
    ).limit(8).all()

    return render_template(
        "admin_dashboard.html",
        stats=stats,
        pending_events=pending_events,
        recent_regs=recent_regs
    )


# ==========================================
# APPROVE / REJECT EVENTS
# ==========================================

@app.route(
    "/admin/event/<int:event_id>/<action>",
    methods=["POST"]
)
@login_required
@roles_required("admin")
def moderate_event(event_id, action):

    event = Event.query.get_or_404(
        event_id
    )

    if action not in ("approve", "reject"):

        abort(400)

    event.status = (
        "approved"
        if action == "approve"
        else "rejected"
    )

    db.session.commit()

    flash(
        f"Event {action}d.",
        "success"
    )

    return redirect(
        url_for("admin_dashboard")
    )


# ==========================================
# MANAGE USERS
# ==========================================

@app.route(
    "/admin/users",
    methods=["GET", "POST"]
)
@login_required
@roles_required("admin")
def manage_users():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).lower().strip()

        role = request.form.get(
            "role", "student"
        )

        user = User.query.filter_by(
            email=email
        ).first()

        if user and role in (
            "student",
            "organizer",
            "admin"
        ):

            user.role = role

            db.session.commit()

            flash(
                "User role updated.",
                "success"
            )

        else:

            flash(
                "User not found or invalid role.",
                "danger"
            )

    users = User.query.order_by(
        User.created_at.desc()
    ).all()

    return render_template(
        "users.html",
        users=users
    )


# ==========================================
# EVENT FEEDBACK
# ==========================================

@app.route(
    "/feedback/<int:event_id>",
    methods=["POST"]
)
@login_required
@roles_required("student")
def feedback(event_id):

    event = Event.query.get_or_404(
        event_id
    )

    reg = Registration.query.filter_by(
        user_id=current_user().id,
        event_id=event.id
    ).first()

    if not reg:

        abort(403)

    try:

        rating = int(
            request.form.get("rating", 5)
        )

        if rating < 1 or rating > 5:

            raise ValueError()

    except ValueError:

        flash(
            "Rating must be between 1 and 5.",
            "danger"
        )

        return redirect(
            url_for("my_events")
        )

    existing = Feedback.query.filter_by(
        user_id=current_user().id,
        event_id=event.id
    ).first()

    if existing:

        existing.rating = rating

        existing.comment = request.form.get(
            "comment", ""
        )

    else:

        db.session.add(
            Feedback(
                user_id=current_user().id,
                event_id=event.id,
                rating=rating,
                comment=request.form.get(
                    "comment", ""
                )
            )
        )

    db.session.commit()

    flash(
        "Thanks for your feedback!",
        "success"
    )

    return redirect(
        url_for("my_events")
    )


# ==========================================
# CONTACT PAGE
# ==========================================

@app.route(
    "/contact",
    methods=["GET", "POST"]
)
def contact():

    if request.method == "POST":

        flash(
            "Thanks! Your message has been noted for the demo.",
            "success"
        )

        return redirect(
            url_for("contact")
        )

    return render_template(
        "contact.html"
    )


# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(403)
def forbidden(error):

    return render_template(
        "message.html",
        title="Access denied",
        message="You do not have permission to view this page."
    ), 403


@app.errorhandler(404)
def not_found(error):

    return render_template(
        "message.html",
        title="Page not found",
        message="The page you requested could not be found."
    ), 404


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize():

    with app.app_context():

        db.create_all()

        admin_email = os.environ.get(
            "ADMIN_EMAIL",
            "admin@campusvibe.local"
        )

        admin_password = os.environ.get(
            "ADMIN_PASSWORD",
            "Admin@12345"
        )

        existing_admin = User.query.filter_by(
            email=admin_email
        ).first()

        if not existing_admin:

            admin = User(

                name="CampusVibe Admin",

                email=admin_email,

                password_hash=generate_password_hash(
                    admin_password
                ),

                role="admin",

                college="CampusVibe"
            )

            db.session.add(admin)

            db.session.commit()


# Initialize database when application starts.
# This also works when Gunicorn imports app:app.

initialize()


# ==========================================
# LOCAL DEVELOPMENT SERVER
# ==========================================

if __name__ == "__main__":

    print(
        "CampusVibe is starting at http://127.0.0.1:5000"
    )

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
